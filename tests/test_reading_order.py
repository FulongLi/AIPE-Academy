"""The reading order is said once, by the map, and every lesson repeats it without a difference.

The order in which Foundations and Power Electronics are read is the order of the picture-first lessons in
`curriculum/map.json`: its modules in order and, in each module, its lessons in order. It is the same, step for step, in
English and in Chinese. Two places repeat that order: the field `next` of a record in the catalogue, and the line
"Previous: … Next: …" at the foot of a picture-first lesson. Both were once written by hand, lesson by lesson, and both
drifted when a module was placed between two others. This test holds them to the map.

What `next` does not say: which lessons build on a lesson. That is said by the prerequisites of those lessons.
What stands outside the order: the four older steps named below, which lead into it; stage outlines and guides (they
describe a stage, not a step); articles on the AIPE website; planned entries; the lessons of subjects without a course."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SUBJECTS = ("foundations", "power-electronics")          # the taught courses, in the order they are read
STEPS = ("lesson", "lab", "tutorial")
PICTURE_FIRST = "aipe-lesson-v3"
# Side entrances: steps of the map written before the picture-first form, in one language only and without its foot. No
# picture-first lesson has one as its Previous or Next; each leads on, by `next`, to the step the map puts after it.
SIDE_ENTRANCES = {
    "first-circuit-zh": "dc-circuit-fundamentals-zh",
    "buck-converter-fundamentals": "buck-open-lab",
    "buck-open-lab": "buck-converter",
    "buck-converter": "boost-converter-fundamentals",
}
LABELS = {"en": ("Previous: ", "Next: "), "zh-CN": ("上一课：", "下一课：")}
LINK = r"\[[^\]]*\]\(([^)]*)\)"


def catalogue(root: Path = ROOT) -> dict[str, dict]:
    return {row["slug"]: row for row in json.loads((root / "curriculum/catalogue.json").read_text(encoding="utf-8"))}


def steps_of_the_map(rows: dict[str, dict], root: Path = ROOT) -> list[str]:
    """Every lesson, lab and tutorial of the taught courses, in the order of the map."""
    subjects = {s["domain"]: s for s in json.loads((root / "curriculum/map.json").read_text(encoding="utf-8"))["subjects"]}
    return [slug for domain in SUBJECTS for module in subjects[domain]["modules"] for slug in module["lessons"]
            if slug in rows and rows[slug]["type"] in STEPS]


def reading_order(rows: dict[str, dict], root: Path = ROOT) -> dict[str, list[str]]:
    """The picture-first lessons in the order of the map, for each language."""
    order = {"en": [], "zh-CN": []}
    for slug in steps_of_the_map(rows, root):
        if rows[slug].get("format") == PICTURE_FIRST:
            order[rows[slug]["language"]].append(slug)
    return order


def neighbours(rows: dict[str, dict], root: Path = ROOT) -> dict[str, tuple[str | None, str | None]]:
    """For every lesson of the reading order: the lesson before it and the lesson after it, in its own language."""
    found = {}
    for order in reading_order(rows, root).values():
        for at, slug in enumerate(order):
            found[slug] = (order[at - 1] if at else None, order[at + 1] if at + 1 < len(order) else None)
    return found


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
        cls.order = reading_order(cls.rows)
        cls.neighbours = neighbours(cls.rows)

    def test_every_step_of_the_taught_courses_is_in_the_order_or_a_named_side_entrance(self):
        steps = steps_of_the_map(self.rows)
        self.assertEqual(len(steps), len(set(steps)), "a step stands twice in the map")
        in_the_catalogue = {slug for slug, row in self.rows.items() if row["domain"] in SUBJECTS and row["type"] in STEPS}
        self.assertEqual(set(steps), in_the_catalogue, "a lesson, lab or tutorial of the taught courses is not in the map")
        self.assertEqual(set(steps) - set(self.neighbours), set(SIDE_ENTRANCES))

    def test_the_two_languages_read_the_same_lessons_in_the_same_order(self):
        self.assertEqual(self.order["zh-CN"], [slug + "-zh" for slug in self.order["en"]])
        self.assertGreaterEqual(len(self.order["en"]), 73)

    def test_a_record_names_the_next_lesson_of_the_map_and_nothing_else(self):
        wrong = {slug: (self.rows[slug].get("next"), after) for slug, (_, after) in self.neighbours.items()
                 if self.rows[slug].get("next") != ([after] if after else [])}
        self.assertEqual(wrong, {}, "`next` (recorded, expected from the map) differs")

    def test_a_side_entrance_leads_into_the_order(self):
        steps = steps_of_the_map(self.rows)
        for slug, onward in SIDE_ENTRANCES.items():
            row = self.rows[slug]
            self.assertNotEqual(row.get("format"), PICTURE_FIRST, f"{slug} is a picture-first lesson and belongs in the order")
            self.assertEqual(row["next"], [onward])
            # What it leads to is the step the map puts after it, for a reader of its language.
            later = [s for s in steps[steps.index(slug) + 1:] if self.rows[s]["language"] == row["language"]]
            self.assertEqual(later[0], onward, slug)
            walked = [slug]
            while walked[-1] in SIDE_ENTRANCES:
                walked.append(SIDE_ENTRANCES[walked[-1]])
            self.assertIn(walked[-1], self.neighbours, f"{slug} does not lead to a lesson of the reading order")

    def test_no_lesson_is_read_before_a_lesson_it_requires(self):
        for order in self.order.values():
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
            self.assertEqual(named(text.rstrip("\n").rsplit("\n", 1)[-1], LABELS[row["language"]][0 if before else 1], row["source"]),
                             [self.rows[before or after]["source"]], f"{row['source']}: the line is not the last of the lesson")

    def test_a_foot_that_names_another_lesson_is_found(self):
        self.assertEqual(named("Previous: [A](../a.md). Next: [C](c.md).", "Previous: ", "x/y/b.md"), ["x/a.md"])
        self.assertEqual(named("Previous: [A](../a.md). Next: [C](c.md).", "Next: ", "x/y/b.md"), ["x/y/c.md"])
        self.assertEqual(named("Next on the AIPE website: [C](https://example.org/).", "Next: ", "x/y/b.md"), [])
        self.assertEqual(named("This lesson builds on [B](b.md). Previous: [A](a.md).", "Previous: ", "x/c.md"), ["x/a.md"])

    def test_an_order_that_skips_a_lesson_is_refused(self):
        rows = {slug: dict(row) for slug, row in self.rows.items()}
        first, second, third = self.order["en"][:3]
        rows[first]["next"] = [third]
        wrong = [slug for slug, (_, after) in neighbours(rows).items() if rows[slug].get("next") != ([after] if after else [])]
        self.assertEqual(wrong, [first])


if __name__ == "__main__":
    unittest.main()
