"""Curriculum map tests: every module and lesson placed once, order respects prerequisites, planned is never available."""
import importlib.util
import json
import re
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

    @staticmethod
    def plan_a_lesson(data):
        """A planned lesson that exists only in a copy: the map itself may hold none once its courses are written."""
        module = data["subjects"][-1]["modules"][-1]
        data["entries"].append({
            "slug": "a-lesson-of-the-test", "kind": "planned", "title": "A lesson of the test", "module": module["id"], "language": "en",
            "learning_objective": "Stand for a lesson that is planned and not written.", "prerequisites": [],
        })
        module["lessons"].append("a-lesson-of-the-test")

    def test_planned_lessons_are_never_available_and_carry_no_address(self):
        # The rule is shown on a planned lesson of the copy, and holds for every planned lesson the map has.
        self.mutate(self.plan_a_lesson)
        built = json.loads(curriculum_map.build(self.root)[curriculum_map.MAP_JSON])
        made = [lesson for subject in built["subjects"] for module in subject["modules"] for lesson in module["lessons"] if lesson["kind"] == "planned"]
        self.assertIn("a-lesson-of-the-test", [lesson["slug"] for lesson in made])
        self.assertEqual(built["counts"]["planned"], len(made))
        planned = [lesson for _, _, lesson in self.lessons() if lesson["kind"] == "planned"]
        for lesson in made + planned:
            self.assertEqual(lesson["availability"], "planned")
            self.assertNotIn("url", lesson)
        # Nothing that is not a record of this repository may read as available.
        repository = {row["slug"] for row in json.loads((ROOT / "generated/lessons.json").read_text(encoding="utf-8"))["lessons"]}
        for _, _, lesson in self.lessons():
            if lesson["availability"] in {"available", "draft", "outline"}:
                self.assertIn(lesson["slug"], repository)

    def test_named_gaps_are_planned_or_taught(self):
        # The power-electronics course is the one being completed; grid-connected converters follow it directly.
        # The other subjects are deferred: their lessons are listed in docs/roadmap.md, not in the map.
        wanted = {
            "power-electronics": ["pe.topologies", "pe.devices", "pe.passives", "pe.boost", "pe.gate-driving", "pe.magnetics", "pe.thermal",
                                  "pe.inverters", "pe.modelling", "pe.control", "pe.emi-pcb", "pe.practical"],
            "foundations": ["f.dynamics", "f.ac", "f.signals", "f.magnetism"],
            "power-systems": ["ps.grid-converters"],
        }
        by_module = {module["id"]: module for subject in self.payload()["subjects"] for module in subject["modules"]}
        for modules in wanted.values():
            for module_id in modules:
                self.assertTrue(by_module[module_id]["lessons"], module_id)

    def test_every_power_electronics_module_has_at_least_one_lesson_placed(self):
        subject = next(s for s in self.payload()["subjects"] if s["domain"] == "power-electronics")
        for module in subject["modules"]:
            self.assertTrue(module["lessons"], module["id"])

    def test_planned_lessons_belong_to_the_course_being_completed(self):
        data = json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))
        modules = {m["id"]: m for m in curriculum_map.catalogue.load_taxonomy(ROOT)["modules"]}
        for entry in data["entries"]:
            if entry["kind"] == "planned":
                domain = modules[entry["module"]]["domain"]
                # The courses being written: each has its plan in docs/course-plans/, which tests/test_course_plans.py reads.
                self.assertIn(domain, ("power-systems", "machines-and-drives", "renewable-energy"), entry["slug"])
                self.assertTrue((ROOT / "docs/course-plans" / f"{domain}.md").is_file(), entry["slug"])

    def test_lessons_taken_out_of_the_map_are_kept_in_the_roadmap(self):
        roadmap = (ROOT / "docs/roadmap.md").read_text(encoding="utf-8")
        placed = {e["slug"] for e in json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))["entries"]}
        written = {row["slug"] for row in json.loads((ROOT / "curriculum/catalogue.json").read_text(encoding="utf-8"))}
        modules = {m["id"] for m in curriculum_map.catalogue.load_taxonomy(ROOT)["modules"]}
        rows = re.findall(r"^\| [^|]*\(`([a-z0-9-]+)`\) \| `([a-z.-]+)` \|", roadmap, flags=re.M)
        listed = [slug for slug, _ in rows]
        self.assertGreaterEqual(len(listed), 15)
        self.assertEqual(len(listed), len(set(listed)), "a lesson is listed once")
        self.assertFalse(set(listed) & (placed | written), "a lesson cannot be in the roadmap and in the map or the catalogue at once")
        self.assertLessEqual({module for _, module in rows}, modules)
        for slug in ("buck-discontinuous-conduction", "ideal-and-real-transformer", "dc-power-flow-and-sensitivities", "per-unit-system"):
            self.assertIn(slug, listed)
        # The lessons of the three subjects that were deferred here are in the map now, planned or written.
        for slug in ("lines-and-cables", "newton-raphson-power-flow", "dc-machine-model-and-torque-speed-curve", "maximum-power-point-tracking"):
            self.assertIn(slug, placed | written)
        # A lesson named as the replacement of another exists: it is written or placed in the map.
        for line in roadmap[roadmap.index("## Removed because another lesson covers them"):].splitlines():
            if line.startswith("| ") and "(`" in line:
                for slug in re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+)`", line.split("|")[3]):
                    self.assertIn(slug, placed | written, f"the roadmap names {slug} as a replacement, and it is nowhere")

    def test_the_seven_stage_path_and_the_tracks_follow_the_map(self):
        taxonomy = curriculum_map.catalogue.load_taxonomy(ROOT)
        subjects = {s["domain"]: s for s in json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))["subjects"]}
        order = [m["id"] for domain in ("foundations", "power-electronics") for m in subjects[domain]["modules"]]
        path = next(p for p in taxonomy["learning_paths"] if p["id"] == "power-electronics-core")
        staged = [m for stage in path["stages"] for m in stage["modules"]]
        # Every module of the two subjects is in one stage, and the stages are consecutive pieces of the map order.
        self.assertEqual(staged, order, "the stages must hold the modules of the map, in its order")
        place = {}
        for domain in ("foundations", "power-electronics"):
            for module in subjects[domain]["modules"]:
                for slug in module["lessons"]:
                    place[slug] = (module["id"], len(place))
        for stage in path["stages"]:
            placed = [slug for slug in stage["lessons"] if slug in place]
            for slug in placed:
                self.assertIn(place[slug][0], stage["modules"], f"{slug} is listed in stage {stage['id']} and its module is in another")
            self.assertEqual(placed, sorted(placed, key=lambda slug: place[slug][1]), f"stage {stage['id']} lists its lessons out of the order of the map")
        track_of = {m["id"]: m["track"] for m in taxonomy["modules"]}
        pe_order = [m["id"] for m in subjects["power-electronics"]["modules"]]
        first_seen = list(dict.fromkeys(track_of[m] for m in pe_order))
        tracks = sorted((t for t in taxonomy["tracks"] if t["domain"] == "power-electronics"), key=lambda t: t["order"])
        self.assertEqual([t["id"] for t in tracks], first_seen, "track order must be the order in which the map first reaches each track")
        for domain in ("power-systems", "machines-and-drives", "renewable-energy"):
            first_seen = list(dict.fromkeys(track_of[m["id"]] for m in subjects[domain]["modules"]))
            tracks = sorted((t for t in taxonomy["tracks"] if t["domain"] == domain), key=lambda t: t["order"])
            self.assertEqual([t["id"] for t in tracks], first_seen, f"{domain}: track order must be the order in which the map first reaches each track")

    def test_the_reference_reading_map_names_lessons_as_they_are(self):
        text = (ROOT / "references/power-electronics-reading-map.md").read_text(encoding="utf-8")
        table = text[text.index("## Where Each Area Sits In The Curriculum Map"):text.index("Where AIPE Academy differs on purpose")]
        entries = {e["slug"]: e["kind"] for e in json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))["entries"]}
        written = {row["slug"] for row in json.loads((ROOT / "curriculum/catalogue.json").read_text(encoding="utf-8")) if row["type"] == "lesson"}
        modules = {m["id"] for m in curriculum_map.catalogue.load_taxonomy(ROOT)["modules"]}
        named = re.findall(r"`([a-z0-9-]+)` \((written|article|planned)\)", table)
        self.assertGreaterEqual(len(named), 30)
        for slug, state in named:
            self.assertEqual("written" if slug in written else entries.get(slug), state, f"the reading map calls {slug} {state}")
        rows = [line for line in table.splitlines() if line.startswith("| ") and "---" not in line and "Knowledge area" not in line]
        self.assertEqual(len(rows), 16, "one row for each knowledge area of the list above the table")
        for line in rows:
            for module in re.findall(r"`([a-z]+\.[a-z-]+)`", line.split("|")[2]):
                self.assertIn(module, modules)

    def test_a_subject_says_whether_it_is_deferred_and_the_build_holds_it_to_that(self):
        generated = json.loads((ROOT / "generated/curriculum-map.json").read_text(encoding="utf-8"))
        plans = {s["domain"]: s["plan"] for s in generated["subjects"]}
        self.assertEqual(plans, dict.fromkeys(("foundations", "power-electronics", "power-systems", "machines-and-drives", "renewable-energy"), "active"))
        for subject in generated["subjects"]:
            empty = [m["id"] for m in subject["modules"] if not m["lessons"]]
            self.assertEqual([m["id"] for m in subject["modules"] if m["deferred"]], empty)
            self.assertEqual(subject["modules_deferred"], len(empty))
        rendered = (ROOT / "generated/curriculum-map.md").read_text(encoding="utf-8")
        self.assertEqual(rendered.count("**Deferred.**") + rendered.count("**Partly deferred.**"), 0)
        self.assertIn("### 4.1", rendered)

        # A subject whose modules hold nothing cannot be called active, and one that is planned cannot be called deferred.
        def claim(data):
            next(s for s in data["subjects"] if s["domain"] == "machines-and-drives")["plan"] = "deferred"
        self.mutate(claim)
        with self.assertRaisesRegex(ValueError, "states the plan"):
            curriculum_map.build(self.root)

        # The other claim is tested on a subject that exists only in the copy: one domain, one track and one module
        # that holds nothing. No real subject is emptied, so nothing a real subject comes to hold (records, learning
        # paths, figures, interactive manifests) can be met before the claim is.
        def restore(data):
            next(s for s in data["subjects"] if s["domain"] == "machines-and-drives")["plan"] = "active"
            data["subjects"].append({
                "domain": "made-up-subject", "plan": "active", "overview": [],
                "order_rationale": "A subject of the test only: one module, and nothing in it.",
                "modules": [{"id": "mu.nothing", "lessons": []}],
            })
        self.mutate(restore)
        paths = self.root / "curriculum/taxonomy.json"
        taxonomy = json.loads(paths.read_text(encoding="utf-8"))
        words = {"en": "Made-up subject", "zh": "虚构学科"}
        taxonomy["domains"].append({**taxonomy["domains"][-1], "id": "made-up-subject", "order": 1 + max(d["order"] for d in taxonomy["domains"]), "title": words, "summary": words})
        taxonomy["tracks"].append({"id": "made-up-track", "domain": "made-up-subject", "order": 1, "title": words, "summary": words})
        taxonomy["modules"].append({"id": "mu.nothing", "domain": "made-up-subject", "track": "made-up-track", "title": words, "summary": words, "requires": [], "related": []})
        paths.write_text(json.dumps(taxonomy), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Subject made-up-subject states the plan 'active', and its modules show 'deferred'"):
            curriculum_map.build(self.root)

        # The same subject may say that it is deferred, and the map then gives it one line instead of an empty module.
        def defer(data):
            data["subjects"][-1]["plan"] = "deferred"
        self.mutate(defer)
        outputs = curriculum_map.build(self.root)
        subject = json.loads(outputs[curriculum_map.MAP_JSON])["subjects"][-1]
        self.assertEqual((subject["domain"], subject["plan"], subject["modules_deferred"]), ("made-up-subject", "deferred", 1))
        self.assertEqual(outputs[curriculum_map.MAP_MD].count("**Deferred.**"), 1)

    def test_the_paths_of_the_three_subjects_follow_the_map(self):
        # Power Systems, Machines and Drives and Renewable Energy each have one path. Its stages are consecutive pieces
        # of the subject's order in the map, every module that holds a lesson of this repository is in one of them, and
        # a stage lists exactly those lessons, in the map's order. A stage of prerequisites from another subject may
        # stand before them.
        taxonomy = curriculum_map.catalogue.load_taxonomy(ROOT)
        subjects = {s["domain"]: s for s in json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))["subjects"]}
        records = {row["slug"] for row in json.loads((ROOT / "curriculum/catalogue.json").read_text(encoding="utf-8"))}
        domain_of = {m["id"]: m["domain"] for m in taxonomy["modules"]}
        for path_id, domain in (("power-systems-intro", "power-systems"), ("machines-and-drives-intro", "machines-and-drives"),
                                ("renewable-energy-intro", "renewable-energy")):
            path = next(p for p in taxonomy["learning_paths"] if p["id"] == path_id)
            own = {m["id"]: [slug for slug in m["lessons"] if slug in records] for m in subjects[domain]["modules"]}
            with_lessons = [module for module, slugs in own.items() if slugs]
            staged = [module for stage in path["stages"] for module in stage["modules"] if domain_of[module] == domain]
            self.assertEqual(staged, [module for module in own if module in staged], f"{path_id}: the stages must follow the order of the map")
            self.assertEqual([module for module in with_lessons if module not in staged], [], f"{path_id}: a module with lessons is in no stage")
            for stage in path["stages"]:
                modules = [module for module in stage["modules"] if domain_of[module] == domain]
                if modules:
                    self.assertEqual(stage["lessons"], [slug for module in modules for slug in own[module]], f"{path_id}, stage {stage['id']}")
            listed = [slug for stage in path["stages"] for slug in stage["lessons"]]
            self.assertEqual(len(listed), len(set(listed)), path_id)

    def test_stage_outline_pages_list_the_modules_of_their_stage(self):
        path = next(p for p in curriculum_map.catalogue.load_taxonomy(ROOT)["learning_paths"] if p["id"] == "power-electronics-core")
        for stage in path["stages"]:
            if stage["id"] in ("00-orientation", "01-foundations"):
                continue
            page = (ROOT / "curriculum" / stage["id"] / "README.md").read_text(encoding="utf-8")
            self.assertTrue(page.startswith("# " + stage["title"]["en"].replace(" · ", ": ") + "\n"), stage["id"])
            section = page[page.index("## Modules of this stage"):].split("\n## ", 1)[0]
            self.assertEqual(re.findall(r"^\d+\. .*\(`(pe\.[a-z-]+)`\)$", section, flags=re.M), stage["modules"], stage["id"])

    def test_lesson_before_a_stage_outline_it_needs_is_refused(self):
        def swap(data):
            lessons = next(m for s in data["subjects"] for m in s["modules"] if m["id"] == "pe.buck")["lessons"]
            lessons.append(lessons.pop(lessons.index("converters")))
        self.mutate(swap)
        with self.assertRaisesRegex(ValueError, "before its prerequisite"):
            curriculum_map.build(self.root)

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
                    if "capacitors-in-power-converters" in module["lessons"]:
                        module["lessons"].remove("capacitors-in-power-converters")
        self.mutate(drop)
        with self.assertRaisesRegex(ValueError, "missing from the map"):
            curriculum_map.build(self.root)

    def test_lesson_before_its_prerequisite_is_refused(self):
        def reverse(data):
            module = next(m for s in data["subjects"] for m in s["modules"] if m["id"] == "pe.magnetics")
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
            self.plan_a_lesson(data)
            data["entries"][-1]["url"] = "https://aipel.co.uk/resources/blog/not-written/"
        self.mutate(self.plan_a_lesson)
        curriculum_map.build(self.root)                         # the planned lesson alone is accepted
        shutil.copy(ROOT / "curriculum/map.json", self.path)
        self.mutate(address)
        with self.assertRaises(Exception):
            curriculum_map.build(self.root)

    def test_slug_clash_with_the_catalogue_is_refused(self):
        self.mutate(lambda d: d["entries"][0].update(slug="orientation"))
        with self.assertRaisesRegex(ValueError, "repeats a slug"):
            curriculum_map.build(self.root)


if __name__ == "__main__":
    unittest.main()
