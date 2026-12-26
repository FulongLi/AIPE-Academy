"""No lesson may call planned a lesson that is written, and no lesson may link a lesson that is only planned.

The map (curriculum/map.json) holds what is planned; the catalogue holds what is written. Lessons are written at
different times, so a sentence such as "Next: Inductor design step by step (planned)" becomes untrue on the day that
lesson is written, without any change to the file that says it. This test reads every lesson against the map and the
catalogue as they are now.

What it can see: a written lesson named by its title or by a link, in the words a "planned" belongs to. What it cannot
see: a paraphrase ("the planned lesson on soft switching"); that is for whoever turns a planned entry into a lesson."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
# The forms in which a lesson says that something is planned, and the words each form belongs to.
MARKER = re.compile(r"\(planned\)|（计划中）")                                   # after a name: "X (planned)"
ADJECTIVE = re.compile(r"\bplanned (?:lessons?|follow-on lessons?)\b|计划中的(?:课程|[一二两三四几]课|课)|计划中关于")   # before a name
PREDICATE = re.compile(r"\b(?:is|are) planned\b|尚在计划中|还在计划中")              # after a clause: "X and Y are planned"
SENTENCE_END = re.compile(r"[.!?]\s|[。！？;；]|\n")
LINK = re.compile(r"\]\(([^)]+)\)")


def sources() -> dict[str, dict]:
    """Every lesson file of the catalogue: path -> record."""
    rows = json.loads((ROOT / "curriculum/catalogue.json").read_text(encoding="utf-8"))
    return {row["source"]: row for row in rows if row.get("source", "").endswith(".md")}


def written() -> list[dict]:
    return [row for row in json.loads((ROOT / "curriculum/catalogue.json").read_text(encoding="utf-8")) if row["type"] == "lesson"]


def planned() -> list[dict]:
    return [entry for entry in json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))["entries"] if entry["kind"] == "planned"]


def before(text: str, at: int, stops: str) -> str:
    """The words that end at `at`: back to the last sentence end, or to the nearest of `stops`."""
    start = max([m.end() for m in SENTENCE_END.finditer(text, 0, at)] + [text.rfind(ch, 0, at) + 1 for ch in stops] + [0, at - 240])
    return text[start:at]


def after(text: str, at: int) -> str:
    """The words that begin at `at`, up to the end of the sentence."""
    end = SENTENCE_END.search(text, at)
    return text[at:min(end.start() if end else len(text), at + 240)]


def names_a_written_lesson(words: str, lessons: list[dict]) -> str | None:
    """The slug of a written lesson that the words name, by its title or by a link to its file."""
    targets = {Path(target).name for target in LINK.findall(words)}
    for row in lessons:
        if row["title"] in words or Path(row["source"]).name in targets:
            return row["slug"]
    return None


def stale_mentions(text: str, lessons: list[dict]) -> list[str]:
    """Each place where the text calls a written lesson planned, as a sentence."""
    found = []
    for match in MARKER.finditer(text):       # "Next: Inductor design step by step (planned)"
        slug = names_a_written_lesson(before(text, match.start(), "(（"), lessons)
        if slug:
            found.append(f"{slug} is written, and is called planned in: {before(text, match.end(), '')[-120:].strip()!r}")
    for match in ADJECTIVE.finditer(text):    # "the planned lesson *Digital control: ...*"
        slug = names_a_written_lesson(after(text, match.end()), lessons)
        if slug:
            found.append(f"{slug} is written, and is called planned in: {after(text, match.start())[:120].strip()!r}")
    for match in PREDICATE.finditer(text):    # "[Core loss and winding loss](...) is planned"
        slug = names_a_written_lesson(before(text, match.start(), ""), lessons)
        if slug:
            found.append(f"{slug} is written, and is called planned in: {before(text, match.end(), '')[-120:].strip()!r}")
    return found


def links_to_planned(text: str, entries: list[dict]) -> list[str]:
    """Each link of the text that points at a lesson the map only plans."""
    targets = [Path(target.split("#")[0].rstrip("/")).name for target in LINK.findall(text)]
    return [f"{entry['slug']} is planned, and is linked" for entry in entries
            if any(name in (entry["slug"], entry["slug"] + ".md", entry["slug"] + ".zh-CN.md") for name in targets)]


class PlannedMentions(unittest.TestCase):
    def test_no_lesson_calls_a_written_lesson_planned(self):
        lessons, found = written(), []
        for path in sorted(sources()):
            found += [f"{path}: {line}" for line in stale_mentions((ROOT / path).read_text(encoding="utf-8"), lessons)]
        self.assertEqual(found, [], "make the mention a link to the lesson")

    def test_no_lesson_links_a_planned_lesson(self):
        entries, found = planned(), []
        for path in sorted(sources()):
            found += [f"{path}: {line}" for line in links_to_planned((ROOT / path).read_text(encoding="utf-8"), entries)]
        self.assertEqual(found, [], "a planned lesson is named without a link")

    def test_a_marker_in_an_english_lesson_follows_the_title_of_a_planned_entry(self):
        # "X (planned)" must name an entry the map holds as planned, so that the marker goes when the lesson comes.
        titles = [entry["title"] for entry in planned()]
        for path, row in sorted(sources().items()):
            if row["language"] != "en":
                continue
            text = (ROOT / path).read_text(encoding="utf-8")
            for match in re.finditer(r"\(planned\)", text):
                words = before(text, match.start(), "")
                self.assertTrue(any(words.rstrip().endswith(title) for title in titles),
                                f"{path}: '(planned)' follows no title of a planned entry of the map: {words[-80:]!r}")

    def test_the_check_sees_the_forms_in_which_lessons_said_it(self):
        lessons = [{"slug": "inductor-design-step-by-step", "title": "Inductor design step by step", "source": "curriculum/x/inductor-design-step-by-step.md"},
                   {"slug": "inductor-design-step-by-step-zh", "title": "电感设计：一步一步来", "source": "curriculum/x/inductor-design-step-by-step.zh-CN.md"}]
        stale = ("Previous: [EMI](emi.md). Next: Inductor design step by step (planned).",
                 "The delay is the subject of the planned lesson *Inductor design step by step*.",
                 "Two planned lessons build on this one: *Inductor design step by step* supplies a plant.",
                 "[Inductor design step by step](../x/inductor-design-step-by-step.md) is planned.",
                 "下一课：电感设计：一步一步来（计划中）。",
                 "这是计划中的课程《电感设计：一步一步来》的内容。",
                 "[电感设计：一步一步来](../x/inductor-design-step-by-step.zh-CN.md)尚在计划中。")
        for sentence in stale:
            self.assertEqual(len(stale_mentions(sentence, lessons)), 1, sentence)
        fine = ("Next: [Inductor design step by step](../x/inductor-design-step-by-step.md).",
                "See [Inductor design step by step](a/inductor-design-step-by-step.md); grid-connected converters (`ps.grid-converters`, planned) use it too.",
                "Next: The grid-following converter and its PLL (planned). Before it: [Inductor design step by step](a/inductor-design-step-by-step.md).",
                "Its planned follow-on on PV systems will reuse these quantities.",
                "计划中的电流可以取自这个工具。",
                "这是计划中关于软开关的一课的内容。其他频率留给[电感设计：一步一步来](../x/inductor-design-step-by-step.zh-CN.md)。")
        for sentence in fine:
            self.assertEqual(stale_mentions(sentence, lessons), [], sentence)
        entry = [{"slug": "grid-forming-converters", "title": "Grid-forming converters"}]
        self.assertEqual(len(links_to_planned("See [Grid-forming converters](../grid/grid-forming-converters.md).", entry)), 1)
        self.assertEqual(len(links_to_planned("见[构网型变流器](../grid/grid-forming-converters.zh-CN.md)。", entry)), 1)
        self.assertEqual(links_to_planned("Next: Grid-forming converters (planned).", entry), [])


if __name__ == "__main__":
    unittest.main()
