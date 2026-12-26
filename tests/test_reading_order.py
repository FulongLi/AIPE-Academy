"""The reading order is said once, by the map, and every lesson repeats it without a difference.

A course is read in the order of its picture-first lessons in `curriculum/map.json`: the modules in order and, in each
module, the lessons in order. Foundations and Power Electronics are one course, read one after the other; Power
Systems, Electric Machines and Drives and Renewable Energy are a course each. The order is the same, step for step, in
English and in Chinese. Two places repeat it: the field `next` of a record in the catalogue, and the line
"Previous: … Next: …" at the foot of a picture-first lesson. Both were once written by hand, lesson by lesson, and both
drifted when a module was placed between two others. This test holds them to the map.

While a course is being written, its order is the order of the lessons written so far: the last of them has no Next
until the lesson after it exists, and whoever writes that lesson gives its neighbour the line in the same change.

What `next` does not say: which lessons build on a lesson. That is said by the prerequisites of those lessons.
What stands outside the order: the older steps named below, which lead into it; stage outlines and guides (they
describe a stage, not a step); articles on the AIPE website; planned entries."""
import json
from pathlib import Path
import re
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
COURSES = (("foundations", "power-electronics"), ("power-systems",), ("machines-and-drives",), ("renewable-energy",))
STEPS = ("lesson", "lab", "tutorial")
PICTURE_FIRST = "aipe-lesson-v3"
# Side entrances: steps of the map written before the picture-first form, in one language only and without its foot. No
# picture-first lesson has one as its Previous or Next; each leads on, by `next`, to the step the map puts after it for
# a reader of its language (to nothing, while no such step is written). One that is rewritten as a picture-first lesson
# joins the order and needs no change here.
SIDE_ENTRANCES = {"first-circuit-zh", "buck-converter-fundamentals", "buck-open-lab", "buck-converter",
                  "three-phase-fundamentals", "solar-pv-fundamentals"}
LABELS = {"en": ("Previous: ", "Next: "), "zh-CN": ("上一课：", "下一课：")}
LINK = r"\[[^\]]*\]\(([^)]*)\)"


def catalogue(root: Path = ROOT) -> dict[str, dict]:
    return {row["slug"]: row for row in json.loads((root / "curriculum/catalogue.json").read_text(encoding="utf-8"))}


def steps_of_the_map(rows: dict[str, dict], root: Path = ROOT) -> list[list[str]]:
    """For each course: every lesson, lab and tutorial of it that is written, in the order of the map."""
    subjects = {s["domain"]: s for s in json.loads((root / "curriculum/map.json").read_text(encoding="utf-8"))["subjects"]}
    return [[slug for domain in course for module in subjects[domain]["modules"] for slug in module["lessons"]
             if slug in rows and rows[slug]["type"] in STEPS] for course in COURSES]


def reading_orders(rows: dict[str, dict], root: Path = ROOT) -> list[dict[str, list[str]]]:
    """For each course: its picture-first lessons in the order of the map, for each language."""
    orders = []
    for steps in steps_of_the_map(rows, root):
        order = {"en": [], "zh-CN": []}
        for slug in steps:
            if rows[slug].get("format") == PICTURE_FIRST:
                order[rows[slug]["language"]].append(slug)
        orders.append(order)
    return orders


def neighbours(rows: dict[str, dict], root: Path = ROOT) -> dict[str, tuple[str | None, str | None]]:
    """For every lesson of a reading order: the lesson before it and the lesson after it, in its course and language."""
    found = {}
    for course in reading_orders(rows, root):
        for order in course.values():
            for at, slug in enumerate(order):
                found[slug] = (order[at - 1] if at else None, order[at + 1] if at + 1 < len(order) else None)
    return found


def onward(slug: str, rows: dict[str, dict], root: Path = ROOT) -> str | None:
    """The step the map puts after a step in its course, for a reader of its language."""
    for steps in steps_of_the_map(rows, root):
        if slug in steps:
            later = [s for s in steps[steps.index(slug) + 1:] if rows[s]["language"] == rows[slug]["language"]]
            return later[0] if later else None
    raise KeyError(slug)


def named(text: str, label: str, source: str) -> list[str]:
    """The files that `label` is followed by a link to, as paths from the root of the repository."""
    return [from_root(Path(source).parent, path) for path in re.findall(re.escape(label) + LINK, text)]


def from_root(folder: Path, path: str) -> str:
    """`path` as written in a file of `folder`, as a path from the root of the repository."""
    parts: list[str] = []
    for part in (folder / path).parts:
        if part == "..":
            parts.pop()
        elif part != ".":
            parts.append(part)
    return "/".join(parts)


class ReadingOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = catalogue()
        cls.orders = reading_orders(cls.rows)
        cls.neighbours = neighbours(cls.rows)

    def test_every_step_of_a_course_is_in_its_order_or_a_named_side_entrance(self):
        steps = [slug for course in steps_of_the_map(self.rows) for slug in course]
        self.assertEqual(len(steps), len(set(steps)), "a step stands twice in the map")
        domains = {domain for course in COURSES for domain in course}
        in_the_catalogue = {slug for slug, row in self.rows.items() if row["domain"] in domains and row["type"] in STEPS}
        self.assertEqual(set(steps), in_the_catalogue, "a lesson, lab or tutorial of a course is not in the map")
        self.assertLessEqual(set(steps) - set(self.neighbours), SIDE_ENTRANCES, "a step is neither picture-first nor a named side entrance")

    def test_the_two_languages_read_the_same_lessons_in_the_same_order(self):
        for course, order in zip(COURSES, self.orders):
            self.assertEqual(order["zh-CN"], [slug + "-zh" for slug in order["en"]], course)
        self.assertGreaterEqual(len(self.orders[0]["en"]), 73)

    def test_a_record_names_the_next_lesson_of_the_map_and_nothing_else(self):
        wrong = {slug: (self.rows[slug].get("next"), after) for slug, (_, after) in self.neighbours.items()
                 if self.rows[slug].get("next") != ([after] if after else [])}
        self.assertEqual(wrong, {}, "`next` (recorded, expected from the map) differs")

    def test_a_side_entrance_leads_into_the_order(self):
        for slug in sorted(SIDE_ENTRANCES - set(self.neighbours)):
            row = self.rows[slug]
            self.assertNotEqual(row.get("format"), PICTURE_FIRST, f"{slug} is a picture-first lesson and belongs in the order")
            # What it leads to is the step the map puts after it, for a reader of its language; nothing, while none is written.
            after = onward(slug, self.rows)
            self.assertEqual(row["next"], [after] if after else [], slug)
            walked = [slug]
            while walked[-1] is not None and walked[-1] not in self.neighbours:
                walked.append(onward(walked[-1], self.rows))
            self.assertLessEqual(set(walked[:-1]), SIDE_ENTRANCES, f"{slug} leads on through a step that is no side entrance")

    def test_no_lesson_is_read_before_a_lesson_it_requires(self):
        for course in self.orders:
            for order in course.values():
                place = {slug: at for at, slug in enumerate(order)}
                for slug in order:
                    for required in self.rows[slug]["prerequisites"]:
                        if required in place:
                            self.assertLess(place[required], place[slug], f"{slug} is read before {required}, which it requires")

    def test_the_foot_of_every_picture_first_lesson_names_its_neighbours_in_the_map(self):
        for slug, (before, after) in self.neighbours.items():
            row = self.rows[slug]
            text = (ROOT / row["source"]).read_text(encoding="utf-8")
            for label, neighbour in zip(LABELS[row["language"]], (before, after)):
                expected = [self.rows[neighbour]["source"]] if neighbour else []
                self.assertEqual(named(text, label, row["source"]), expected,
                                 f"{row['source']}: what follows “{label.strip()}” is not the map's neighbour")
            if before or after:
                self.assertEqual(named(text.rstrip("\n").rsplit("\n", 1)[-1], LABELS[row["language"]][0 if before else 1], row["source"]),
                                 [self.rows[before or after]["source"]], f"{row['source']}: the line is not the last of the lesson")

    def test_a_foot_that_names_another_lesson_is_found(self):
        self.assertEqual(named("Previous: [A](../a.md). Next: [C](c.md).", "Previous: ", "x/y/b.md"), ["x/a.md"])
        self.assertEqual(named("Previous: [A](../a.md). Next: [C](c.md).", "Next: ", "x/y/b.md"), ["x/y/c.md"])
        self.assertEqual(named("Next on the AIPE website: [C](https://example.org/).", "Next: ", "x/y/b.md"), [])
        self.assertEqual(named("This lesson builds on [B](b.md). Previous: [A](a.md).", "Previous: ", "x/c.md"), ["x/a.md"])

    def test_an_order_that_skips_a_lesson_is_refused(self):
        rows = {slug: dict(row) for slug, row in self.rows.items()}
        first, second, third = self.orders[0]["en"][:3]
        rows[first]["next"] = [third]
        wrong = [slug for slug, (_, after) in neighbours(rows).items() if rows[slug].get("next") != ([after] if after else [])]
        self.assertEqual(wrong, [first])

    def test_a_course_that_is_being_written_ends_at_its_last_written_lesson(self):
        # A course with one lesson: it is first and last at once. With two: each is the other's neighbour, and no more.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "curriculum").mkdir()
            lessons = {"power-systems": ["a", "a-zh", "b", "b-zh", "planned-c"], "machines-and-drives": ["m", "m-zh"]}
            subjects = [{"domain": domain, "modules": [{"id": domain, "lessons": lessons.get(domain, [])}]} for course in COURSES for domain in course]
            (root / "curriculum/map.json").write_text(json.dumps({"subjects": subjects}), encoding="utf-8")
            rows = {slug: {"slug": slug, "type": "lesson", "format": PICTURE_FIRST, "language": "zh-CN" if slug.endswith("-zh") else "en"}
                    for slug in ("a", "a-zh", "b", "b-zh", "m", "m-zh")}
            found = neighbours(rows, root)
        self.assertEqual(found, {"a": (None, "b"), "b": ("a", None), "a-zh": (None, "b-zh"), "b-zh": ("a-zh", None),
                                 "m": (None, None), "m-zh": (None, None)})


if __name__ == "__main__":
    unittest.main()
