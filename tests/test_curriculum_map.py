"""Curriculum map tests: every module and lesson placed once, order respects prerequisites, planned is never available."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("curriculum_map", ROOT / "scripts/build_curriculum_map.py")
curriculum_map = importlib.util.module_from_spec(spec)
spec.loader.exec_module(curriculum_map)


class CurriculumMapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for path in ("schemas", "curriculum", "references", "labs", "assets"):
            shutil.copytree(ROOT / path, self.root / path)
        self.path = self.root / "curriculum/map.json"

    def tearDown(self):
        self.temp.cleanup()

    def mutate(self, fn):
        data = json.loads(self.path.read_text(encoding="utf-8"))
        fn(data)
        self.path.write_text(json.dumps(data), encoding="utf-8")

    def payload(self):
        return json.loads(curriculum_map.build()[curriculum_map.MAP_JSON])

    def lessons(self):
        for subject in self.payload()["subjects"]:
            for module in subject["modules"]:
                for lesson in module["lessons"]:
                    yield subject, module, lesson

    def test_generated_files_are_current_and_deterministic(self):
        outputs = curriculum_map.build()
        for relative, text in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), text, relative)
        self.assertEqual(outputs, curriculum_map.build())

    def test_five_subjects_in_order(self):
        self.assertEqual([s["domain"] for s in self.payload()["subjects"]],
                         ["foundations", "power-electronics", "power-systems", "machines-and-drives", "renewable-energy"])

    def test_every_catalogue_lesson_is_placed_once(self):
        catalogue = json.loads((ROOT / "generated/lessons.json").read_text(encoding="utf-8"))["lessons"]
        placed = [lesson["slug"] for _, _, lesson in self.lessons()]
        placed += [r["slug"] for s in self.payload()["subjects"] for r in s["overview"]]
        self.assertEqual(len(placed), len(set(placed)))
        self.assertTrue({row["slug"] for row in catalogue}.issubset(placed))

    def test_thirty_four_website_articles_are_placed_and_linked(self):
        articles = [lesson for _, _, lesson in self.lessons() if lesson["kind"] == "article"]
        self.assertEqual(len(articles), 34)
        self.assertEqual(len({a["url"] for a in articles}), 34)
        for article in articles:
            self.assertEqual(article["availability"], "external")
            self.assertTrue(article["url"].startswith("https://aipel.co.uk/resources/blog/"), article["slug"])
            self.assertTrue(article["learning_objectives"][0])
            self.assertGreater(article["estimated_time"], 0)

    def test_planned_lessons_are_never_available_and_carry_no_address(self):
        planned = [lesson for _, _, lesson in self.lessons() if lesson["kind"] == "planned"]
        self.assertTrue(planned)
        for lesson in planned:
            self.assertEqual(lesson["availability"], "planned")
            self.assertNotIn("url", lesson)
        # Nothing that is not a record of this repository may read as available.
        repository = {row["slug"] for row in json.loads((ROOT / "generated/lessons.json").read_text(encoding="utf-8"))["lessons"]}
        for _, _, lesson in self.lessons():
            if lesson["availability"] in {"available", "draft", "outline"}:
                self.assertIn(lesson["slug"], repository)

    def test_named_gaps_are_planned_or_taught(self):
        wanted = {
            "power-electronics": ["pe.devices", "pe.gate-driving", "pe.magnetics", "pe.thermal", "pe.inverters", "pe.control", "pe.emi-pcb"],
            "power-systems": ["ps.per-unit", "ps.power-flow", "ps.faults", "ps.grid-converters"],
            "machines-and-drives": ["md.transformers", "md.dc-machines", "md.induction-machines", "md.pmsm", "md.foc"],
        }
        by_module = {module["id"]: module for subject in self.payload()["subjects"] for module in subject["modules"]}
        for modules in wanted.values():
            for module_id in modules:
                self.assertTrue(by_module[module_id]["lessons"], module_id)

    def test_every_module_has_at_least_one_lesson_placed(self):
        for subject in self.payload()["subjects"]:
            for module in subject["modules"]:
                self.assertTrue(module["lessons"], module["id"])

    def test_module_before_its_requirement_is_refused(self):
        def swap(data):
            modules = next(s for s in data["subjects"] if s["domain"] == "power-electronics")["modules"]
            modules.insert(0, modules.pop(next(i for i, m in enumerate(modules) if m["id"] == "pe.buck")))
        self.mutate(swap)
        with self.assertRaisesRegex(ValueError, "before its requirement"):
            curriculum_map.build(self.root)

    def test_missing_module_is_refused(self):
        self.mutate(lambda d: d["subjects"][0]["modules"].pop())
        with self.assertRaisesRegex(ValueError, "exactly once"):
            curriculum_map.build(self.root)

    def test_unplaced_entry_is_refused(self):
        def drop(data):
            for subject in data["subjects"]:
                for module in subject["modules"]:
                    if "per-unit-system" in module["lessons"]:
                        module["lessons"].remove("per-unit-system")
        self.mutate(drop)
        with self.assertRaisesRegex(ValueError, "missing from the map"):
            curriculum_map.build(self.root)

    def test_lesson_before_its_prerequisite_is_refused(self):
        def reverse(data):
            module = next(m for s in data["subjects"] for m in s["modules"] if m["id"] == "ps.faults")
            module["lessons"].reverse()
        self.mutate(reverse)
        with self.assertRaisesRegex(ValueError, "before its prerequisite"):
            curriculum_map.build(self.root)

    def test_unknown_prerequisite_is_refused(self):
        self.mutate(lambda d: d["entries"][0]["prerequisites"].append("no-such-lesson"))
        with self.assertRaisesRegex(ValueError, "unknown prerequisite"):
            curriculum_map.build(self.root)

    def test_planned_lesson_with_an_address_is_refused(self):
        def address(data):
            entry = next(e for e in data["entries"] if e["kind"] == "planned")
            entry["url"] = "https://aipel.co.uk/resources/blog/not-written/"
        self.mutate(address)
        with self.assertRaises(Exception):
            curriculum_map.build(self.root)

    def test_slug_clash_with_the_catalogue_is_refused(self):
        self.mutate(lambda d: d["entries"][0].update(slug="orientation"))
        with self.assertRaisesRegex(ValueError, "repeats a slug"):
            curriculum_map.build(self.root)


if __name__ == "__main__":
    unittest.main()
