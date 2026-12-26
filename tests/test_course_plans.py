"""The plans of the three courses being written, the map and the catalogue say the same thing.

`docs/course-plans/<subject>.md` is what the writer of a subject works from: the lessons in order, each with its
module, titles, objectives, prerequisites, worked example and interactive figure, and the running design that every
lesson computes with. Three writers work from three such plans at once, so a difference between a plan, the map and
what gets written has to fail here and not be found by a reader.

    planned          the entry of the map repeats the block of the plan: module, title, one-line objective, prerequisites
    written          the record of the catalogue keeps the module, both titles and the prerequisites the block names
                     (those of them that are written; one that is still planned cannot be named by a record, so a
                     prerequisite appears in the record on the day the lesson it names is merged)
    running design   the table in the plan is what the design module prints, and every lab of the subject imports it
"""
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLANS = ROOT / "docs/course-plans"
# subject -> (folder of its labs, design module, labs written before the design existed)
SUBJECTS = {
    "power-systems": ("labs/power-systems", "network_design", {"three_phase.py"}),
    "machines-and-drives": ("labs/machines-and-drives", "drive_design", set()),
    "renewable-energy": ("labs/renewable-energy", "plant_design", {"pv_model.py"}),
}
PICTURE_FIRST = "aipe-lesson-v3"
# The reference lessons these subjects had before the plans were made. They stay as they are, outside the plans.
ON_MAIN_BEFORE_THE_PLANS = {"three-phase-fundamentals", "solar-pv-fundamentals"}
FIELDS = ("Title", "Module", "In one line", "Prerequisites", "Worked example", "Interactive figure", "Batch")


def blocks(domain: str) -> list[dict]:
    """The lesson blocks of a plan, in its order."""
    text = (PLANS / f"{domain}.md").read_text(encoding="utf-8")
    section = text[text.index("\n## Lessons\n"):text.index("\n## Batches\n")]
    found = []
    for number, slug, body in re.findall(r"^### (\d+)\. `([a-z0-9-]+)`\n(.*?)(?=^### |\Z)", section, flags=re.M | re.S):
        fields = dict(re.findall(r"^- \*\*([^*]+):\*\* ?(.*)$", body, flags=re.M))
        english, _, chinese = fields.get("Title", "").partition(" · ")
        found.append({"number": int(number), "slug": slug, "fields": fields, "en": english, "zh": chinese,
                      "module": fields.get("Module", "").strip("`"), "line": fields.get("In one line", ""),
                      "prerequisites": re.findall(r"`([a-z0-9-]+)`", fields.get("Prerequisites", "")),
                      "abilities": re.findall(r"^  \d+\. (.+)$", body, flags=re.M)})
    return found


def batch_needs(domain: str) -> dict[int, str]:
    """Batch -> what the plan says it needs on main from another new subject."""
    text = (PLANS / f"{domain}.md").read_text(encoding="utf-8")
    return {int(batch): needs for batch, needs in re.findall(r"^\| (\d+) \| [^|]+ \| ([^|]+) \|$", text[text.index("\n## Batches\n"):], flags=re.M)}


class CoursePlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map = json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))
        cls.entries = {entry["slug"]: entry for entry in cls.map["entries"]}
        cls.rows = {row["slug"]: row for row in json.loads((ROOT / "curriculum/catalogue.json").read_text(encoding="utf-8"))}
        cls.plans = {domain: blocks(domain) for domain in SUBJECTS}
        cls.subject_of = {block["slug"]: domain for domain, plan in cls.plans.items() for block in plan}

    def test_a_plan_holds_the_lessons_of_its_subject_in_the_order_of_the_map(self):
        for subject in self.map["subjects"]:
            if subject["domain"] not in SUBJECTS:
                continue
            # Not in a plan: articles of the website, Chinese editions (a block names both titles), and the reference
            # lessons that stood before the plans were made.
            in_map = [(slug, module["id"]) for module in subject["modules"] for slug in module["lessons"]
                      if self.entries.get(slug, {}).get("kind") != "article" and not slug.endswith("-zh") and slug not in ON_MAIN_BEFORE_THE_PLANS]
            plan = self.plans[subject["domain"]]
            self.assertEqual([(block["slug"], block["module"]) for block in plan], in_map, subject["domain"])
            self.assertEqual([block["number"] for block in plan], list(range(1, len(plan) + 1)), subject["domain"])
            self.assertEqual(subject["plan"], "active")

    def test_every_block_is_complete(self):
        for domain, plan in self.plans.items():
            self.assertGreaterEqual(len(plan), 15, domain)
            batches = [int(block["fields"]["Batch"]) for block in plan]
            self.assertEqual(batches, sorted(batches), f"{domain}: the batches follow the order of the lessons")
            for block in plan:
                for field in FIELDS:
                    self.assertTrue(block["fields"].get(field, "").strip(), f"{block['slug']}: {field}")
                self.assertTrue(block["en"] and block["zh"], block["slug"])
                self.assertRegex(block["zh"], r"[\u4e00-\u9fff]", block["slug"])
                self.assertIn(len(block["abilities"]), (3, 4), f"{block['slug']}: three or four things the reader can do")
                self.assertTrue(block["line"].endswith("."), block["slug"])
                for slug in block["prerequisites"]:
                    self.assertTrue(slug in self.rows or slug in self.entries, f"{block['slug']} requires {slug}, which is nowhere")

    def test_a_planned_entry_repeats_its_block(self):
        planned = 0
        for plan in self.plans.values():
            for block in plan:
                entry = self.entries.get(block["slug"])
                if entry is None:
                    self.assertIn(block["slug"], self.rows, f"{block['slug']} is neither planned in the map nor written")
                    continue
                planned += 1
                self.assertEqual((entry["kind"], entry["language"]), ("planned", "en"), block["slug"])
                self.assertEqual((entry["title"], entry["module"], entry["learning_objective"], entry["prerequisites"]),
                                 (block["en"], block["module"], block["line"], block["prerequisites"]), block["slug"])
        every = {entry["slug"] for entry in self.map["entries"] if entry["kind"] == "planned"}
        self.assertEqual(every, {block["slug"] for plan in self.plans.values() for block in plan if block["slug"] in self.entries},
                         "a planned entry of the map has no block in a plan")
        self.assertEqual(planned, len(every))

    def test_a_written_lesson_keeps_what_its_block_names(self):
        for plan in self.plans.values():
            for block in plan:
                row = self.rows.get(block["slug"])
                if row is None:
                    continue
                self.assertEqual((row["module"], row.get("format")), (block["module"], PICTURE_FIRST), block["slug"])
                twin = self.rows.get(block["slug"] + "-zh")
                self.assertIsNotNone(twin, f"{block['slug']} has no Chinese edition")
                self.assertEqual((row["title"], twin["title"]), (block["en"], block["zh"]), block["slug"])
                written = [slug for slug in block["prerequisites"] if slug in self.rows]
                self.assertEqual(sorted(row["prerequisites"]), sorted(written),
                                 f"{block['slug']}: the record names other prerequisites than the plan (a planned one cannot be named yet)")
                self.assertEqual(sorted(twin["prerequisites"]), sorted(slug + "-zh" if slug + "-zh" in self.rows else slug for slug in written),
                                 block["slug"] + "-zh")

    def test_a_batch_says_what_it_needs_from_the_other_two_subjects(self):
        for domain, plan in self.plans.items():
            needs = batch_needs(domain)
            self.assertEqual(sorted(needs), sorted({int(block["fields"]["Batch"]) for block in plan}), domain)
            for block in plan:
                for slug in block["prerequisites"]:
                    other = self.subject_of.get(slug)
                    if other not in (None, domain) and slug not in ON_MAIN_BEFORE_THE_PLANS:
                        self.assertIn(f"`{slug}`", needs[int(block["fields"]["Batch"])],
                                      f"{block['slug']} needs {slug} of {other}, and its batch does not say so")

    def test_the_table_of_a_running_design_is_what_its_module_prints(self):
        for domain, (folder, module, _) in SUBJECTS.items():
            printed = subprocess.run([sys.executable, str(ROOT / folder / f"{module}.py")], capture_output=True, text=True, check=True).stdout.rstrip("\n")
            text = (PLANS / f"{domain}.md").read_text(encoding="utf-8")
            self.assertEqual(text.count("```text\n"), 1, domain)
            self.assertEqual(text.split("```text\n", 1)[1].split("\n```", 1)[0], printed, f"{domain}: run python {folder}/{module}.py and paste its output")

    def test_every_lab_of_a_subject_computes_with_its_running_design(self):
        for domain, (folder, module, older) in SUBJECTS.items():
            for path in sorted((ROOT / folder).glob("*.py")):
                if path.name == f"{module}.py" or path.name in older:
                    continue
                self.assertRegex(path.read_text(encoding="utf-8"), rf"(?m)^(?:import {module}\b|from {module} import )",
                                 f"{path.relative_to(ROOT)} does not import {module}: a lab takes the running design from there and restates none of it")

    def test_no_two_labs_share_a_name(self):
        # Every folder of labs is on the path of the figure builder and of the tests: a name used twice would hide a lab.
        names = [path.name for path in (ROOT / "labs").rglob("*.py")]
        self.assertEqual(sorted(names), sorted(set(names)))

    def test_the_guide_for_the_writers_names_every_plan(self):
        guide = (PLANS / "README.md").read_text(encoding="utf-8")
        for domain in SUBJECTS:
            self.assertIn(f"]({domain}.md)", guide)


if __name__ == "__main__":
    unittest.main()
