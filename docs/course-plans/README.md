# Course plans: three courses, three writers

Power Systems, Electric Machines and Drives and Renewable Energy were written at the same time, by one writer each,
from three plans. All 51 lessons are written and merged, as drafts in English and Chinese. The plans stay as the
record of what each lesson teaches, with the running design it computes with, and this page stays as the way a
lesson is added to one of the three courses or a fourth course is written beside them.

| Subject | Plan | Lessons | Running design |
| --- | --- | --- | --- |
| Power Systems | [power-systems.md](power-systems.md) | 20 | the course network, `labs/power-systems/network_design.py` |
| Electric Machines and Drives | [machines-and-drives.md](machines-and-drives.md) | 16 | the course drive, `labs/machines-and-drives/drive_design.py` |
| Renewable Energy | [renewable-energy.md](renewable-energy.md) | 15 | the course plant, `labs/renewable-energy/plant_design.py` |

A plan gives, for every lesson, its slug, module, titles in both languages, what the reader can do afterwards, its
prerequisites, the one worked example it carries and the interactive figure it has. This page says what the plans do
not: who owns which file, how a lesson enters the hand-maintained lists without a conflict, in which order the work is
merged, and what the first course (Foundations and Power Electronics) taught about working side by side.

The form of a lesson is not repeated here. It is `templates/lesson-template-visual.md` and section 2a of
`docs/curriculum-guide.md`, and the build and the tests enforce it.

## Who owns what

There are three writers and one steward. A writer owns the files of its subject. The steward owns everything shared,
takes main into a branch before it is merged, and merges.

**A writer creates and edits**

| What | Where | Name |
| --- | --- | --- |
| lesson, both editions | `curriculum/<domain>/<track>/` | `<slug>.md`, `<slug>.zh-CN.md`; the track is the track of the lesson's module |
| lab | `labs/power-systems/`, `labs/machines-and-drives/`, `labs/renewable-energy/` | `ps_<topic>.py`, `md_<topic>.py`, `re_<topic>.py`: every folder of labs is on one path, so no two labs of the repository may share a name |
| figure module | `scripts/lesson_figures/` | `ps01_<topic>.py`, `md01_<topic>.py`, `re01_<topic>.py`: the letters of the subject and the number of the lesson in its plan; `PREFIX` is the same with a hyphen (`ps01-`); `OUT` is `assets/<domain>/<track>`, the track of the lesson's module |
| test | `tests/` | `test_ps01_<topic>.py` and so on: one file per lesson, its class built on `tests/lesson_checks.py` |
| catalogue records | `curriculum/catalogue.json` | at the place of its subject (below) |
| map | `curriculum/map.json` | its own planned entries and the lesson lists of its own modules |
| website notes | `docs/website-integration.md` | the section of its subject, which is already there |
| its plan | `docs/course-plans/<domain>.md` | only where a lesson departs from it, and the pull request says where and why |

**A writer does not edit** (and says so to the steward when something there is in the way)

- the running designs: `network_design.py`, `drive_design.py`, `plant_design.py`. A number of a design changes for all
  lessons at once or not at all; ask. A parameter that a lesson needs and no design holds (a time constant, a limit,
  a setting) is not made a constant of a lab: ask, and the steward adds it to the design, with its test and its line
  in the plan.
- the drawing kits and the figure style: `scripts/schematic_kit.py`, `scripts/block_kit.py`, `scripts/phasor_kit.py`,
  `scripts/figure_style.py`, `scripts/figure_tools.py`, `scripts/interactive_figures.py`,
  `scripts/schematic_symbols.json`, and every `scripts/build_*.py`. When a kit refuses a drawing, the drawing gets
  room; when a symbol or a glyph is missing, ask for it. Nothing is drawn by hand-placed lines.
- the shared checks: `tests/lesson_checks.py`, `tests/visual_lesson_checks.py`, `tests/test_reading_order.py`,
  `tests/test_planned_mentions.py`, `tests/test_course_plans.py`, `tests/test_running_designs.py`,
  `tests/test_drawing_kits.py`, `tests/test_curriculum_map.py` and the other tests that are not a lesson's own. A
  shared check that refuses a lesson is information about the lesson. If it is wrong, say so; do not go round it.
- `curriculum/taxonomy.json`, `references/*.json`, `schemas/`, `templates/`, `.github/`, `AGENTS.md`, the entry
  documents (`README.md`, `README.zh-CN.md`, `START-HERE.md`, `curriculum/README.md`, `docs/learning-paths.md`),
  `docs/curriculum-guide.md` and `docs/roadmap.md`. The steward brings these up to date when a batch is merged.
- anything under `generated/` and every generated figure by hand: they are written by the builders only.
- the lessons, labs, figures and tests of another subject, of Foundations and of Power Electronics, and the two
  reference lessons `three-phase-fundamentals` and `solar-pv-fundamentals` with their labs `three_phase.py` and
  `pv_model.py` (the course plant is built on `pv_model.py`). One exception: the `next` of those two records, which
  the first batch of their subject sets (below).

## How a lesson enters the lists

Three writers add to the same lists. Each list has a place per subject, so that two branches never change
neighbouring lines.

1. **Catalogue** (`curriculum/catalogue.json`): two records per lesson, English then Chinese. Power Systems inserts
   after the last record of `power-systems`, Renewable Energy after the last record of `renewable-energy`, Electric
   Machines and Drives at the end of the file. Take a record of a picture-first lesson as the model. `title`,
   `module` and `prerequisites` are those of the plan; the Chinese record has the Chinese title and the `-zh` slugs;
   `status` is `draft`, the Chinese `translation_status` is `machine-translation`, `sources_verification` is
   `not-verified-online`. `academic_references` names only courses that `references/mit-ocw-catalogue.json` already
   holds, and the lesson links the official address of each; it may be empty.
2. **Prerequisites across subjects.** A record can only name a lesson that exists. Normally that is no question: a
   batch is merged only when the lessons it needs from another subject are on main. While a writer works ahead on a
   batch whose needs are not on main yet, the record leaves that prerequisite out and the lesson does not link it;
   both are added, by the writer, when main with the needed lesson is taken in before the batch is sent.
   `tests/test_course_plans.py` fails on main if a record lacks a prerequisite of its plan that is written. The
   batch table of each plan says which batch needs what.
3. **Map** (`curriculum/map.json`): delete the planned entry of the lesson and put the Chinese slug after the English
   one in the lesson list of the module. Nothing else in the map changes.
4. **Reading order.** A course here is a subject: each of the three has its own order, with a first and a last
   lesson. `next` of a record is the next picture-first lesson of the course in the map, in the same
   language, and the last line of a lesson is `Previous: […](…). Next: […](…).` (`上一课：[…](…)。下一课：[…](…)。`)
   with those two neighbours and nothing else under those two labels (`docs/curriculum-guide.md`, section 2b). A
   course that is being written ends at its last written lesson: that lesson has no `next` and no "Next", and the pull
   request that adds the lesson after it gives it both. The first lesson of a course has no "Previous". The reference
   lesson of a subject is a side entrance: no lesson has it as Previous or Next, and its record's `next` is the first
   lesson written after it in the map (`per-unit-system`, `pv-modules-strings-and-partial-shading`).
   `tests/test_reading_order.py` holds all of this.
5. **Website notes** (`docs/website-integration.md`): one paragraph per batch in the section of the subject: the pages
   that are new, their figures and which figure is interactive.
6. **Nothing else.** The workflow runs every lab of the three folders by itself. The learning paths of the taxonomy,
   the entry documents and the reference documents are the steward's.
7. **Regenerate** with the builders named in `AGENTS.md`, then run `python -m unittest discover -s tests`.

## Batches and the order of merging

A subject is written in the order of its plan, in the batches its plan names, one pull request per batch.

- Every pull request is based on main. A writer may go on with the next batch before the last one is merged, on a
  branch that starts from the head of the last one; its pull request is opened when the batch before it is merged and
  main has been taken in. No pull request is based on another branch.
- A batch is sent for checking when: main is taken in; everything is regenerated; the whole suite passes; every lab
  runs in a clean environment with the standard library alone; every lesson has been read by an independent reader
  (a fresh session or a person who is given the lesson, its figures and its lab, and none of the writer's notes) who
  recomputes its numbers, and what that reader found is dealt with; and the pull request says plainly what was not
  checked.
- Merging is serial. The order between subjects is free, with one condition: a batch is merged when the lessons it
  needs from another new subject are on main. Those are few and point backwards: batch 3 of Electric Machines and
  Drives needs batch 1 of Power Systems; batch 3 of Renewable Energy needs batch 1 of Power Systems and batches 1
  and 2 of Electric Machines and Drives. A batch that waits is not held up otherwise: its writer goes on.
- The steward takes main into the branch, regenerates, runs the suite and merges on the word of the planning session.
  Where a merge of lists needs more than a union, or a kit rule or a shared check refuses something, the steward comes
  back to the writer.

## What the first course taught

Each of these cost a round of repair in the first course. The left column is what happened; the right is what a
writer does so that it does not happen again.

| What went wrong | What to do |
| --- | --- |
| Lessons brought their own build script and their own copies of the checks, which then had to be moved onto a common harness one by one. | One figure module in `scripts/lesson_figures/` on `scripts/figure_tools.py`, one test class on `tests/lesson_checks.py`. No new build script, no copied check, no list of modules to edit. |
| Two branches appended to the same end of a list, and every merge was a conflict resolved by hand. | The places above. Do not reformat a list, do not reorder it, do not touch lines of another subject. |
| `next` named "lessons that build on this one" in some records and the next lesson in others, and the last lines of lessons drifted from the map. | `next` and the last line are the reading order and nothing else (point 4 above). What builds on a lesson is said by the prerequisites of the later lesson. |
| Lessons said of another lesson that it was "planned" or "the next lesson will show", and the sentence became untrue on the day that lesson was merged, in a file nobody touched. | Never write that a lesson is planned, coming or next unless it is on main or in the same pull request, and then link it. Where a later lesson would be the natural thing to point to, name the question and leave the lesson out. `tests/test_planned_mentions.py` reads every lesson for this. |
| Two lessons used slightly different values for the same circuit. | Every parameter comes from the running design by import. A lab restates none; a lesson states no number its lab does not print; a test asserts every number of the worked example. Where the plan quotes a number, the lab must reproduce it, and if it does not, the plan or the design is wrong: say so. A number is said with what it is: peak or RMS, air gap or shaft, at nominal voltage or from the power flow. |
| A worked example held thirty numbers. | Fifteen at most, fractions and multiples in words included; the lab prints the rest. |
| A figure had text outside the canvas in the narrow Chinese edition, or a read-out of an interactive figure that no frame showed. | Look at every figure and every frame in all four editions before sending, the narrow Chinese one first. The common checks test the canvas and that each read-out stands in drawn text; they do not test that a figure can be read. |
| An interactive figure flattened the lesson's own figure, or its steps left the range the lesson speaks about. | The interactive figure is the one of the plan: one parameter, twelve frames at most, each frame a complete figure drawn by the same function, the default frame equal to the plain figure, the axis fixed across the frames. If the frames of a planned figure turn out not to differ visibly, say so and propose another parameter; do not ship a figure in which nothing moves. |
| A schematic drawn with hand-placed lines had to be redrawn with the kit. | Every circuit and single-line diagram through `Schematic`, every block diagram through `BlockDiagram`, every phasor diagram through `PhasorDiagram`. |
| The same term had two Chinese words in two lessons. | The table of terms at the foot of each plan. A term that is missing there is added to the plan in the pull request that first uses it. |
| A percentage was written "125 %" in lessons and "125%" in figures. | With a space, in both editions, in text and in figures. |
| A test read a key that its lab did not have, and failed on main after a merge. | A test of a lesson imports its lab and reads what the lab returns; where two lessons must agree, one test compares the two labs. |
| A link to an English page stood in a Chinese lesson without saying so. | `（英文）` after the link. This applies to the two reference lessons, which have no Chinese edition. |

## What a lesson of these subjects must say

- Every parameter of the running designs is representative and assumed. A lesson says so where it introduces the
  design, and its lab says so in its output. Nothing is a measurement, and no figure imitates an instrument or a
  nameplate of a product.
- A standard, a grid code or a manufacturer's data sheet is described in words: what it asks and why. Its numbers,
  tables, curves and limits are not reproduced. Where a lesson needs a limit to compute with (a voltage band, a relay
  law, a ride-through characteristic), it uses the assumed one of the design and calls it assumed.
- Every time series is the synthetic day of `plant_design.py`, and the lesson says that it is synthetic.
- Sources are further reading. No textbook is opened, quoted or followed, no figure is traced or redrawn, and no
  exercise is taken over. A course of MIT OpenCourseWare is named only from `references/mit-ocw-catalogue.json`, with
  its official address and the paragraph on non-affiliation that the template carries.

## Open points

- The lessons are drafts. No source has been verified online, the Chinese editions are machine translations that no
  native reader has gone through, and the pages have not been looked at on the website.
- The schematic kit has no open state for the breaker and no machine symbol with a second electrical port. Two
  single-line diagrams of Power Systems draw the open breaker with a label, and one figure of Renewable Energy draws
  the doubly-fed generator with a marked rotor terminal on the machine symbol. When the kit has the symbols, those
  figures are redrawn with them.
- The two reference lessons `three-phase-fundamentals` and `solar-pv-fundamentals` are in the thirteen-section form
  and have no Chinese edition; the tutor workflow and the entry documents are built on them, and they keep the status
  `available`. They stay as they are. A Chinese reader of the two courses is therefore sent to an English page at the
  start, as a Chinese reader of Power Electronics is for the buck converter. Whether they get a Chinese edition, or a
  picture-first lesson beside them, is not decided here.
- `references/mit-ocw-catalogue.json` maps its courses to the modules of Power Systems and Renewable Energy and to none
  of Electric Machines and Drives, whose modules were added later. A lesson may still name a course of the catalogue;
  the mapping is for the steward to bring up to date, with the verification the catalogue asks for.
