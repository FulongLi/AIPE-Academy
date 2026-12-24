"""Validate curriculum/map.json and build the public curriculum map.

Input (hand-maintained): curriculum/map.json - for every subject the teaching
order of its modules and, inside each module, the order of its lessons. A
lesson is a record of curriculum/catalogue.json (kept in this repository) or
an entry of the map: an 'article' on the AIPE website, linked and not copied,
or a 'planned' lesson that does not exist yet.

Outputs (deterministic, committed, checked in CI):
  generated/curriculum-map.json   subjects -> modules -> lessons with kind and availability
  generated/curriculum-map.md     the same map as a readable document

    python scripts/build_curriculum_map.py          # rebuild
    python scripts/build_curriculum_map.py --check  # fail if stale

generated/lessons.json is not touched: it lists only lessons whose source is
in this repository, because the website turns each of its records into a page.

The build fails if a module or a lesson is missing or placed twice, if a
module comes before a module of the same subject that it requires, if a
prerequisite is unknown, circular or, inside one subject, taught later than
the lesson that needs it, and if a planned lesson carries an address.
"""
from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("build_catalogue", Path(__file__).with_name("build_catalogue.py"))
catalogue = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(catalogue)

MAP_JSON = "generated/curriculum-map.json"
MAP_MD = "generated/curriculum-map.md"
SCHEMA_VERSION = "0.1.0"
# How a reader may use a lesson. Only the first three exist in this repository.
AVAILABILITY = {"available": "available", "draft": "draft", "outline": "outline"}


def build(root: Path = ROOT) -> dict:
    root = root.resolve()
    built = catalogue.build(root)
    lessons = {row["slug"]: row for row in built[catalogue.LESSONS_OUT]["lessons"]}
    graph = built[catalogue.GRAPH_OUT]
    modules = {m["id"]: m for m in graph["modules"]}
    domains = {d["id"]: d for d in graph["domains"]}
    data = catalogue.read_json(root / "curriculum/map.json")
    catalogue.validator(root, "curriculum-map.schema.json").validate(data)

    entries: dict[str, dict] = {}
    urls: set[str] = set()
    for entry in data["entries"]:
        slug = entry["slug"]
        if slug in entries or slug in lessons:
            raise ValueError(f"Map entry {slug} repeats a slug of the map or of the catalogue")
        module = modules.get(entry["module"])
        if module is None:
            raise ValueError(f"Map entry {slug} names unknown module {entry['module']}")
        for covered in entry.get("covers", []):
            if covered not in modules or covered == entry["module"]:
                raise ValueError(f"Map entry {slug} covers unknown or primary module {covered}")
        if entry["kind"] == "article":
            if entry["url"] in urls:
                raise ValueError(f"Map entry {slug} repeats an article address")
            urls.add(entry["url"])
        entries[slug] = entry

    def module_of(slug: str):
        return lessons[slug]["module"] if slug in lessons else entries[slug]["module"]

    def domain_of(slug: str) -> str:
        return lessons[slug]["domain"] if slug in lessons else modules[entries[slug]["module"]]["domain"]

    if sorted(s["domain"] for s in data["subjects"]) != sorted(domains):
        raise ValueError("The map must list every domain of the taxonomy exactly once")
    position: dict[str, tuple[str, int]] = {}
    outlines: set[str] = set()
    for subject in data["subjects"]:
        domain = subject["domain"]
        listed = [m["id"] for m in subject["modules"]]
        expected = {m for m in modules if modules[m]["domain"] == domain}
        if len(listed) != len(set(listed)) or set(listed) != expected:
            raise ValueError(f"Subject {domain} must list each of its modules exactly once; difference: {sorted(set(listed) ^ expected)}")
        for index, module_id in enumerate(listed):
            for required in modules[module_id]["requires"]:
                if required in expected and required not in listed[:index]:
                    raise ValueError(f"Subject {domain}: module {module_id} is placed before its requirement {required}")
        counter = 0
        for slug in subject["overview"]:
            if slug not in lessons or lessons[slug]["module"] is not None or lessons[slug]["domain"] != domain:
                raise ValueError(f"Subject {domain} overview may only hold its module-less catalogue records: {slug}")
            if slug in position:
                raise ValueError(f"Lesson {slug} is placed twice")
            position[slug] = (domain, counter)
            outlines.add(slug)
            counter += 1
        for module in subject["modules"]:
            for slug in module["lessons"]:
                if slug not in lessons and slug not in entries:
                    raise ValueError(f"Module {module['id']} lists unknown lesson {slug}")
                if module_of(slug) != module["id"]:
                    raise ValueError(f"Lesson {slug} belongs to module {module_of(slug)}, not {module['id']}")
                if slug in position:
                    raise ValueError(f"Lesson {slug} is placed twice")
                position[slug] = (domain, counter)
                counter += 1
    missing = sorted((set(lessons) | set(entries)) - set(position))
    if missing:
        raise ValueError(f"Lessons missing from the map: {missing}")

    prerequisites = {slug: list(lessons[slug]["prerequisites"]) for slug in lessons}
    prerequisites.update({slug: list(entry["prerequisites"]) for slug, entry in entries.items()})
    for slug, required in prerequisites.items():
        for other in required:
            if other not in position or other == slug:
                raise ValueError(f"Lesson {slug} has an unknown prerequisite {other}")
            # Stage outlines describe a whole stage and stand outside the lesson order.
            if slug in outlines or other in outlines:
                continue
            if position[other][0] == position[slug][0] and position[other][1] > position[slug][1]:
                raise ValueError(f"Lesson {slug} is placed before its prerequisite {other}")
    catalogue.check_acyclic(prerequisites, "Map prerequisite")

    def describe(slug: str) -> dict:
        if slug in lessons:
            row = lessons[slug]
            return {
                "slug": slug, "kind": row["type"], "availability": AVAILABILITY[row["status"]],
                "title": row["title"], "language": row["language"], "url": row["url"],
                "learning_objectives": row["learning_objectives"], "prerequisites": row["prerequisites"],
                "estimated_time": row["estimated_time"], "format": row["format"], "labs": row["labs"],
                "translations": {k: v for k, v in row["translations"].items() if v and v != slug},
            }
        entry = entries[slug]
        record = {
            "slug": slug, "kind": entry["kind"],
            "availability": "external" if entry["kind"] == "article" else "planned",
            "title": entry["title"], "language": entry["language"],
            "learning_objectives": [entry["learning_objective"]], "prerequisites": entry["prerequisites"],
            "covers": entry.get("covers", []),
        }
        for key in ("url", "source_path", "objective_basis", "translations", "estimated_time", "note"):
            if key in entry:
                record[key] = entry[key]
        return record

    subjects = []
    totals: dict[str, int] = {}
    for subject in sorted(data["subjects"], key=lambda s: domains[s["domain"]]["order"]):
        domain = domains[subject["domain"]]
        counts: dict[str, int] = {}
        module_records = []
        for module in subject["modules"]:
            described = [describe(slug) for slug in module["lessons"]]
            for record in described:
                counts[record["availability"]] = counts.get(record["availability"], 0) + 1
            taxonomy = modules[module["id"]]
            module_records.append({
                "id": module["id"], "title": taxonomy["title"], "summary": taxonomy["summary"],
                "track": taxonomy["track"], "requires": taxonomy["requires"], "lessons": described,
            })
        overview = [describe(slug) for slug in subject["overview"]]
        for record in overview:
            counts[record["availability"]] = counts.get(record["availability"], 0) + 1
        for key, value in counts.items():
            totals[key] = totals.get(key, 0) + value
        # What the subject says of itself must be what its modules show: a site can then give one honest line for
        # a deferred subject instead of a row of empty modules.
        empty = [record["id"] for record in module_records if not record["lessons"]]
        shown = "active" if not empty else ("deferred" if len(empty) == len(module_records) else "partly-deferred")
        if subject["plan"] != shown:
            raise ValueError(f"Subject {domain['id']} states the plan '{subject['plan']}', and its modules show '{shown}' ({len(empty)} of {len(module_records)} hold nothing)")
        for record in module_records:
            record["deferred"] = not record["lessons"]
        subjects.append({
            "domain": domain["id"], "order": domain["order"], "title": domain["title"],
            "plan": subject["plan"], "modules_deferred": len(empty),
            "order_rationale": subject["order_rationale"], "counts": dict(sorted(counts.items())),
            "overview": overview, "modules": module_records,
        })
    payload = {
        "schema_version": SCHEMA_VERSION,
        "availability_legend": {
            "available": "a lesson in this repository, ready to study",
            "draft": "a lesson in this repository, complete enough to study with care",
            "outline": "a stage or guide outline in this repository; not a lesson",
            "external": "a technical article on the AIPE website, linked from the map",
            "planned": "does not exist yet",
        },
        "article_source": data["article_source"],
        "counts": dict(sorted(totals.items())),
        "subjects": subjects,
    }
    return {MAP_JSON: catalogue.render(payload), MAP_MD: render_markdown(payload)}


def render_markdown(payload: dict) -> str:
    out = [
        "# AIPE Academy curriculum map",
        "",
        "Generated by `scripts/build_curriculum_map.py` from `curriculum/map.json`, `curriculum/catalogue.json` and",
        "`curriculum/taxonomy.json`. Do not edit by hand.",
        "",
        "Availability: **available** and **draft** are lessons in this repository; **outline** is a stage outline, not a",
        "lesson; **external** is a technical article on the AIPE website; **planned** does not exist yet.",
        "",
        "| Subject | Modules | " + " | ".join(payload["availability_legend"]) + " |",
        "| --- | --- | " + " | ".join("---" for _ in payload["availability_legend"]) + " |",
    ]
    for subject in payload["subjects"]:
        out.append(f"| {subject['title']['en']} | {len(subject['modules'])} | " + " | ".join(str(subject["counts"].get(k, 0)) for k in payload["availability_legend"]) + " |")
    out.append("| **All** | " + str(sum(len(s["modules"]) for s in payload["subjects"])) + " | " + " | ".join(str(payload["counts"].get(k, 0)) for k in payload["availability_legend"]) + " |")
    for subject in payload["subjects"]:
        out += ["", f"## {subject['order']}. {subject['title']['en']}", "", f"Why this order: {subject['order_rationale']}"]
        if subject["overview"]:
            out += ["", "Stage outlines: " + ", ".join(f"`{r['slug']}` ({r['language']})" for r in subject["overview"]) + "."]
        waiting = [module for module in subject["modules"] if module["deferred"]]
        if waiting:
            names = ", ".join(f"{module['title']['en']} (`{module['id']}`)" for module in waiting)
            if subject["plan"] == "deferred":
                lead = "**Deferred.** No module of this subject holds a lesson for now; the lessons thought of for it are listed in `docs/roadmap.md`. Its modules: "
            else:
                lead = (f"**Partly deferred.** {len(waiting)} of the {len(subject['modules'])} modules of this subject hold no lesson for now; "
                        "the lessons thought of for them are listed in `docs/roadmap.md`. They are: ")
            out += ["", lead + names + "."]
        for number, module in enumerate(subject["modules"], 1):
            if module["deferred"]:
                continue
            requires = ", ".join(f"`{r}`" for r in module["requires"]) or "none"
            out += ["", f"### {subject['order']}.{number} {module['title']['en']} (`{module['id']}`)", "", f"Requires: {requires}.", ""]
            ready = [l for l in module["lessons"] if l["availability"] in ("available", "draft")]
            external = [l for l in module["lessons"] if l["availability"] == "external"]
            planned = [l for l in module["lessons"] if l["availability"] == "planned"]
            others = [l for l in module["lessons"] if l["availability"] != "planned"]
            written = len({min([l["slug"], *l.get("translations", {}).values()]) for l in ready})  # a lesson and its translation count once
            out += [f"**{written} of {written + len(planned)} lessons written** · {len(external)} website articles · {len(planned)} planned", ""]
            if others:
                out += ["| Lesson | Kind | Availability | After this you can | Needs |", "| --- | --- | --- | --- | --- |"]
            for lesson in others:
                title = lesson["title"].replace("|", "\\|")
                title = f"[{title}]({lesson['url']})" if lesson["availability"] == "external" else f"{title} (`{lesson['url']}`, {lesson['language']})"
                objective = lesson["learning_objectives"][0].replace("|", "\\|")
                needs = ", ".join(f"`{p}`" for p in lesson["prerequisites"]) or "-"
                out.append(f"| {title} | {lesson['kind']} | {lesson['availability']} | {objective} | {needs} |")
            if planned:
                out += ["", f"<details><summary>Planned, not written: {len(planned)}</summary>", ""]
                out += [f"- {lesson['title']}: {lesson['learning_objectives'][0]}" for lesson in planned]
                out += ["", "</details>"]
    return "\n".join(out) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="Fail if a generated file is stale")
    args = parser.parse_args()
    stale = []
    outputs = build()
    for relative, text in outputs.items():
        target = ROOT / relative
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(relative)
        else:
            target.write_text(text, encoding="utf-8", newline="\n")
    if stale:
        parser.error(f"Stale generated files: {', '.join(stale)}; run python scripts/build_curriculum_map.py")
    import json
    counts = json.loads(outputs[MAP_JSON])["counts"]
    print("Curriculum map: " + ", ".join(f"{value} {key}" for key, value in counts.items()))


if __name__ == "__main__":
    main()
