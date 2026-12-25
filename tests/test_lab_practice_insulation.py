"""Tests of the lab on insulation distances: default values, the geometry against closed forms and against a search
that is written differently, trends, limiting cases, invalid inputs, the command line, and agreement with the labs
of the inverter whose barrier it places."""
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs/power-electronics"
sys.path.insert(0, str(LABS))

import device_core as dev  # noqa: E402
import gate_drive_high_side as high_side_lab  # noqa: E402
import gate_drive_sizing as sizing_lab  # noqa: E402
import practice_insulation as lab  # noqa: E402

MM = 1e-3


def v(quantity: dict) -> float:
    return quantity["value"]


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(LABS / "practice_insulation.py"), *args], capture_output=True, text=True, timeout=120)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


def sampled_creepage(side_a, side_b, slot, steps: int = 240) -> float:
    """The surface path round one slot found another way: points sampled on the edges of the copper, joined
    straight where the slot allows, or over one or two neighbouring corners of the slot (an upper bound that
    approaches the true value as the sampling gets finer)."""
    def edge_points(rect):
        out = []
        for k in range(steps + 1):
            t = k / steps
            out += [(rect.x0 + t * (rect.x1 - rect.x0), rect.y0), (rect.x0 + t * (rect.x1 - rect.x0), rect.y1),
                    (rect.x0, rect.y0 + t * (rect.y1 - rect.y0)), (rect.x1, rect.y0 + t * (rect.y1 - rect.y0))]
        return out

    a_points = [p for rect in side_a for p in edge_points(rect)]
    b_points = [p for rect in side_b for p in edge_points(rect)]
    corners = slot.corners()
    best = min((math.dist(p, q) for p in a_points for q in b_points[::8] if not lab.crosses(p, q, slot)), default=math.inf)
    to_a = [min((math.dist(p, c) for p in a_points if not lab.crosses(p, c, slot)), default=math.inf) for c in corners]
    to_b = [min((math.dist(q, c) for q in b_points if not lab.crosses(q, c, slot)), default=math.inf) for c in corners]
    for i, j in itertools.product(range(4), repeat=2):
        if i == j:
            best = min(best, to_a[i] + to_b[i])
        elif (i - j) % 4 in (1, 3):                      # neighbouring corners: along one edge of the slot
            best = min(best, to_a[i] + math.dist(corners[i], corners[j]) + to_b[j])
        else:                                            # opposite corners: along two edges
            best = min(best, to_a[i] + math.dist(corners[i], corners[(i + 1) % 4]) + math.dist(corners[(i + 1) % 4], corners[j]) + to_b[j])
    return best


class DefaultValues(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def test_the_result_follows_the_lab_contract(self):
        r = self.r
        self.assertEqual(r["model"], "insulation-distances-v1")
        self.assertEqual(r["validation_status"], "analytical-example")
        self.assertTrue(r["assumptions"] and r["limitations"])
        self.assertIn("not a measurement", " ".join(r["limitations"]))
        self.assertIn("not compliance guidance", " ".join(r["limitations"]))
        self.assertTrue(all("assumed" in line or "round physical figure" in line or "describe no product" in line for line in r["assumed"]))
        self.assertTrue(no_nan(r))
        self.assertEqual(lab.analyse(), r)                           # deterministic

    def test_the_voltages_are_those_of_the_inverter(self):
        r = self.r
        self.assertEqual(v(r["voltages"]["working"]), dev.V_DC)
        self.assertEqual(v(r["voltages"]["working"]), v(high_side_lab.analyse()["switch_node"]["swing"]))
        self.assertEqual(v(r["voltages"]["repetitive_peak"]), dev.design_event("off").metrics["v_ds_peak"])
        # The lesson on gate-drive requirements prints the same peak (its lab keeps the gate resistance unrounded).
        sized = v(sizing_lab.analyse()["overshoot"]["turn_off_peak_voltage_sized"])
        self.assertAlmostEqual(v(r["voltages"]["repetitive_peak"]), sized, delta=0.1)
        self.assertEqual(f"{sized:.0f}", "842")
        self.assertEqual(f"{v(r['voltages']['repetitive_peak']):.0f}", "842")
        self.assertAlmostEqual(v(r["voltages"]["overshoot"]), v(r["voltages"]["repetitive_peak"]) - 800.0, places=12)
        self.assertGreater(v(r["voltages"]["assumed_transient"]), v(r["voltages"]["repetitive_peak"]))

    def test_the_cross_sections(self):
        s = self.r["cross_sections"]
        self.assertAlmostEqual(v(s["plain"]["clearance"]), 5.0 * MM, places=12)
        self.assertAlmostEqual(v(s["plain"]["creepage"]), 5.0 * MM, places=12)
        # A groove narrower than the minimum counted width changes nothing.
        self.assertEqual(s["narrow_groove"]["features_counted"], [False])
        self.assertAlmostEqual(v(s["narrow_groove"]["creepage"]), 5.0 * MM, places=12)
        # A counted groove adds twice its depth to the creepage and nothing to the clearance.
        self.assertAlmostEqual(v(s["counted_groove"]["creepage"]), (5.0 + 2 * 1.0) * MM, places=12)
        self.assertAlmostEqual(v(s["counted_groove"]["clearance"]), 5.0 * MM, places=12)
        # A rib adds twice its height to the creepage; the air path goes over its two upper corners.
        self.assertAlmostEqual(v(s["rib"]["creepage"]), (5.0 + 2 * 3.0) * MM, places=12)
        self.assertAlmostEqual(v(s["rib"]["clearance"]), (2 * math.sqrt(1.7 ** 2 + 3.0 ** 2) + 1.6) * MM, places=12)
        self.assertEqual(len(s["rib"]["air_path"]), 4)
        for case in ("plain", "narrow_groove", "counted_groove", "rib"):
            self.assertGreaterEqual(v(s[case]["creepage"]), v(s[case]["clearance"]) - 1e-15)

    def test_the_dc_link_pads(self):
        link = self.r["link"]
        self.assertAlmostEqual(v(link["plain"]["creepage"]), 5.0 * MM, places=12)
        self.assertTrue(link["plain"]["check"]["clearance_kept"])
        self.assertFalse(link["plain"]["check"]["creepage_kept"])
        self.assertAlmostEqual(v(link["plain"]["check"]["creepage_margin"]), -2.5 * MM, places=12)
        self.assertEqual(link["narrow_slot"]["slots_counted"], [False])
        self.assertAlmostEqual(v(link["narrow_slot"]["creepage"]), 5.0 * MM, places=12)
        self.assertAlmostEqual(v(link["slot_as_long_as_the_pads"]["creepage"]), 5.0 * MM, places=12)
        # The slot of the design: round one end, 2 sqrt(1.5^2 + 3^2) + 2 mm.
        self.assertAlmostEqual(v(link["slot"]["creepage"]), (2 * math.sqrt(1.5 ** 2 + 3.0 ** 2) + 2.0) * MM, places=12)
        self.assertAlmostEqual(v(link["slot"]["clearance"]), 5.0 * MM, places=12)
        self.assertTrue(link["slot"]["check"]["passes"])
        self.assertEqual(len(link["slot"]["surface_path"]), 4)
        # The shortest slot that keeps the given creepage gives exactly that creepage.
        needed = v(link["shortest_slot_that_keeps_the_creepage"])
        self.assertAlmostEqual(lab.slot_detour(5.0 * MM, 6.0 * MM, 2.0 * MM, needed), 7.5 * MM, places=12)
        self.assertAlmostEqual(v(lab.analyse(slot_length=needed)["link"]["slot"]["creepage"]), 7.5 * MM, places=9)

    def test_the_sweep_of_the_slot_length(self):
        rows = self.r["link"]["against_slot_length"]
        self.assertEqual([round(v(row["slot_length"]) / MM, 6) for row in rows], [0.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0, 16.0])
        creepage = [v(row["creepage"]) for row in rows]
        self.assertEqual(creepage, sorted(creepage))
        # Up to the length of the pads the slot gains nothing; beyond it the creepage grows.
        self.assertEqual([round(c / MM, 9) for c in creepage[:3]], [5.0, 5.0, 5.0])
        self.assertTrue(all(b > a for a, b in zip(creepage[2:], creepage[3:])))
        self.assertEqual([row["check"]["creepage_kept"] for row in rows], [False] * 5 + [True] * 3)
        self.assertTrue(all(abs(v(row["clearance"]) - 5.0 * MM) < 1e-12 for row in rows))       # the air path crosses the slot

    def test_the_isolator_layouts(self):
        narrow, narrow_slot, wide, wide_trace, wide_slot = self.r["barrier"]["variants"]
        self.assertEqual([x["check"]["passes"] for x in (narrow, narrow_slot, wide, wide_trace, wide_slot)], [False, False, True, False, True])
        self.assertTrue(all(x["check"]["clearance_kept"] for x in (narrow, narrow_slot, wide, wide_trace, wide_slot)))
        self.assertAlmostEqual(v(narrow["creepage"]), 6.5 * MM, places=12)
        # A slot lengthens the path on the board, but the package's own distance then decides.
        self.assertGreater(v(narrow_slot["board"]["creepage"]), v(narrow["board"]["creepage"]))
        self.assertAlmostEqual(v(narrow_slot["board"]["creepage"]), (2 * math.sqrt(2.25 ** 2 + 2.0 ** 2) + 2.0) * MM, places=12)
        self.assertEqual(narrow_slot["creepage_limited_by"], "the package")
        self.assertAlmostEqual(v(narrow_slot["creepage"]), 7.0 * MM, places=12)
        self.assertAlmostEqual(v(wide["creepage"]), 10.5 * MM, places=12)
        self.assertAlmostEqual(v(wide["check"]["creepage_margin"]), 0.5 * MM, places=12)
        # The trace under the body shortens both distances by its reach.
        self.assertAlmostEqual(v(wide_trace["creepage"]), (10.5 - 3.2) * MM, places=12)
        self.assertAlmostEqual(v(wide_trace["clearance"]), (10.5 - 3.2) * MM, places=12)
        self.assertAlmostEqual(v(wide_trace["check"]["creepage_margin"]), -2.7 * MM, places=12)
        self.assertAlmostEqual(v(wide_slot["creepage"]), (2 * math.sqrt(4.25 ** 2 + 2.0 ** 2) + 2.0) * MM, places=12)
        self.assertLess(v(wide_slot["creepage"]), v(wide_slot["package_own"]["creepage"]))

    def test_the_field_at_the_given_clearances(self):
        fld = self.r["field"]
        barrier, link = fld["barrier_transient_at_given_clearance"], fld["link_peak_at_given_clearance"]
        self.assertAlmostEqual(v(barrier["uniform_field"]), 3000.0 / 6e-3, places=6)
        self.assertAlmostEqual(v(barrier["air_figure_over_field"]), 6.0, places=12)
        self.assertAlmostEqual(v(link["uniform_field"]), v(self.r["voltages"]["repetitive_peak"]) / 3.5e-3, places=6)
        self.assertAlmostEqual(v(link["air_figure_over_field"]) * v(link["uniform_field"]), 3.0e6, places=3)


class Geometry(unittest.TestCase):
    def test_the_search_agrees_with_a_sampled_search(self):
        cases = [
            (5.0, 6.0, 3.0, lab.Rect(1.5 * MM, -6 * MM, 3.5 * MM, 6 * MM)),          # the slot of the design
            (5.0, 6.0, 3.0, lab.Rect(1.0 * MM, -4 * MM, 3.0 * MM, 9 * MM)),          # off centre: the short way round wins
            (6.5, 8.0, 1.5, lab.Rect(2.25 * MM, -6 * MM, 4.25 * MM, 6 * MM)),
            (5.0, 6.0, 3.0, lab.Rect(1.5 * MM, -2 * MM, 3.5 * MM, 2 * MM)),          # shorter than the pads: straight past it
        ]
        for gap, facing, reach, slot in cases:
            side_a, side_b = lab.two_strips(gap * MM, facing * MM, reach * MM)
            found = lab.surface_path(side_a, side_b, [slot])
            sampled = sampled_creepage(side_a, side_b, slot)
            self.assertLessEqual(found[0], sampled + 1e-12)
            self.assertAlmostEqual(found[0], sampled, delta=2e-6)
            self.assertAlmostEqual(lab.length(found[1]), found[0], places=15)
            for p, q in zip(found[1], found[1][1:]):
                self.assertFalse(lab.crosses(p, q, slot))
        # The off-centre slot: round the nearer end, by hand.
        side_a, side_b = lab.two_strips(5.0 * MM, 6.0 * MM, 3.0 * MM)
        found = lab.surface_path(side_a, side_b, [lab.Rect(1.0 * MM, -4 * MM, 3.0 * MM, 9 * MM)])
        self.assertAlmostEqual(found[0], (math.hypot(1.0, 1.0) + 2.0 + math.hypot(2.0, 1.0)) * MM, places=12)

    def test_two_slots_side_by_side_are_passed_between_or_round(self):
        side_a, side_b = lab.two_strips(8.0 * MM, 6.0 * MM, 2.0 * MM)
        first, second = lab.Rect(1.5 * MM, -3 * MM, 3.5 * MM, 8 * MM), lab.Rect(4.5 * MM, -8 * MM, 6.5 * MM, 3 * MM)
        found = lab.surface_path(side_a, side_b, [first, second])
        # Under the first slot, up between the two, over the second: 1.5 + 2 + sqrt(1 + 36) + 2 + 1.5 mm.
        self.assertAlmostEqual(found[0], (1.5 + 2.0 + math.hypot(1.0, 6.0) + 2.0 + 1.5) * MM, places=12)
        self.assertGreater(found[0], lab.surface_path(side_a, side_b, [first])[0])

    def test_a_slot_run_to_the_board_edges_leaves_no_path_on_this_face(self):
        side_a, side_b = lab.two_strips(5.0 * MM, 6.0 * MM, 3.0 * MM)
        board = lab.Rect(-5 * MM, -10 * MM, 10 * MM, 10 * MM)
        through = lab.Rect(1.5 * MM, -10 * MM, 3.5 * MM, 10 * MM)
        self.assertIsNone(lab.surface_path(side_a, side_b, [through], board=board))
        shorter = lab.Rect(1.5 * MM, -10 * MM, 3.5 * MM, 6 * MM)                 # open at one edge only: round the other end
        found = lab.surface_path(side_a, side_b, [shorter], board=board)
        self.assertAlmostEqual(found[0], (2 * math.hypot(1.5, 3.0) + 2.0) * MM, places=12)
        self.assertAlmostEqual(lab.air_path(side_a, side_b)[0], 5.0 * MM, places=12)

    def test_the_taut_string_over_a_profile(self):
        self.assertEqual(lab.taut_string([(0, 0), (1, 0), (1, -1), (2, -1), (2, 0), (3, 0)]), [(0, 0), (3, 0)])
        self.assertEqual(lab.taut_string([(0, 0), (1, 0), (1, 2), (2, 2), (2, 0), (3, 0)]), [(0, 0), (1, 2), (2, 2), (3, 0)])
        # A low rib behind a high one is not touched.
        two = lab.section(10 * MM, [{"kind": "rib", "start": 2 * MM, "width": 1 * MM, "size": 4 * MM},
                                    {"kind": "rib", "start": 6 * MM, "width": 1 * MM, "size": 1 * MM}])
        self.assertAlmostEqual(v(two["clearance"]), (math.hypot(2, 4) + 1 + math.hypot(7, 4)) * MM, places=12)
        self.assertAlmostEqual(v(two["creepage"]), (10 + 8 + 2) * MM, places=12)

    def test_creepage_is_never_shorter_than_clearance(self):
        for gap, length, width in itertools.product((3.0, 5.0, 9.0), (0.0, 5.0, 9.0, 20.0), (0.5, 1.5, 2.5)):
            if width >= gap:
                continue
            row = lab.link_layout(gap * MM, width * MM, length * MM, lab.MIN_COUNTED_WIDTH, (1 * MM, 1 * MM))
            self.assertGreaterEqual(v(row["creepage"]), v(row["clearance"]) - 1e-12)
            self.assertAlmostEqual(v(row["clearance"]), gap * MM, places=12)


class TrendsAndLimits(unittest.TestCase):
    def test_a_narrower_slot_stops_counting(self):
        self.assertTrue(lab.analyse(slot_width=1.5 * MM)["link"]["slot_counted"])
        narrow = lab.analyse(slot_width=1.4 * MM)["link"]
        self.assertFalse(narrow["slot_counted"])
        self.assertIsNone(narrow["shortest_slot_that_keeps_the_creepage"])
        self.assertAlmostEqual(v(narrow["slot"]["creepage"]), 5.0 * MM, places=12)
        self.assertTrue(lab.analyse(slot_width=1.4 * MM, min_counted_width=1.0 * MM)["link"]["slot_counted"])

    def test_a_wider_gap_needs_no_slot(self):
        wide = lab.analyse(pad_gap=8.0 * MM, slot_length=0.0)["link"]
        self.assertTrue(wide["plain"]["check"]["passes"])
        self.assertEqual(v(wide["shortest_slot_that_keeps_the_creepage"]), 0.0)

    def test_a_longer_slot_gives_more_creepage_and_the_same_clearance(self):
        values = [lab.analyse(slot_length=each * MM)["link"]["slot"] for each in (7.0, 9.0, 13.0, 30.0)]
        self.assertTrue(all(v(b["creepage"]) > v(a["creepage"]) for a, b in zip(values, values[1:])))
        self.assertTrue(all(abs(v(x["clearance"]) - 5.0 * MM) < 1e-12 for x in values))

    def test_stricter_given_distances_fail_more_layouts(self):
        passes = lambda r: sum(x["check"]["passes"] for x in r["barrier"]["variants"])
        self.assertEqual(passes(lab.analyse()), 2)
        self.assertEqual(passes(lab.analyse(barrier_creepage=11.0 * MM)), 1)       # only the wide package with the slot
        self.assertEqual(passes(lab.analyse(barrier_creepage=12.0 * MM)), 0)       # beyond the package's own distance
        self.assertEqual(passes(lab.analyse(barrier_clearance=6.0 * MM, barrier_creepage=6.0 * MM)), 5)

    def test_the_field_falls_with_distance_and_rises_with_voltage(self):
        base = v(lab.analyse()["field"]["barrier_transient_at_given_clearance"]["air_figure_over_field"])
        self.assertGreater(v(lab.analyse(barrier_clearance=8 * MM)["field"]["barrier_transient_at_given_clearance"]["air_figure_over_field"]), base)
        self.assertLess(v(lab.analyse(transient=5000.0)["field"]["barrier_transient_at_given_clearance"]["air_figure_over_field"]), base)


class InvalidInputs(unittest.TestCase):
    def test_bad_values_are_refused(self):
        for kwargs in ({"slot_length": -1e-3}, {"slot_width": 0.0}, {"pad_gap": -5e-3}, {"slot_width": 5e-3}, {"slot_width": 6e-3},
                       {"link_clearance": 0.0}, {"link_creepage": 3e-3}, {"barrier_creepage": 5e-3}, {"transient": 500.0},
                       {"transient": float("nan")}, {"slot_length": float("inf")}, {"min_counted_width": 0.0}, {"pad_gap": 5.0},
                       {"slot_length": 12.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        with self.assertRaises(ValueError):
            lab.Rect(1.0, 0.0, 0.0, 1.0)
        with self.assertRaises(ValueError):
            lab.profile(5 * MM, [{"kind": "groove", "start": 4 * MM, "width": 2 * MM, "size": 1 * MM}])
        with self.assertRaises(ValueError):
            lab.profile(5 * MM, [{"kind": "wall", "start": 1 * MM, "width": 1 * MM, "size": 1 * MM}])


class CommandLine(unittest.TestCase):
    def test_the_default_run_prints_the_result(self):
        done = run_cli()
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(result, json.loads(json.dumps(lab.analyse())))
        self.assertEqual(f"{v(result['link']['slot']['creepage']) / MM:.1f}", "8.7")

    def test_a_changed_slot(self):
        done = run_cli("--slot-length", "0.008")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertFalse(json.loads(done.stdout)["link"]["slot"]["check"]["passes"])

    def test_a_bad_input_ends_with_code_2(self):
        done = run_cli("--slot-width", "0.01")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
