# Curriculum guide: writing and registering AIPE Academy content

This guide is for contributors adding or revising lessons, labs and metadata.
It describes the v0.2 standard lesson format, the catalogue record, the lab
contract, the academic reference rules and the review checklist.

## 1. Teaching philosophy in one paragraph

Accessible to a beginner, correct for an engineer. Physical intuition before
mathematics; mathematics introduced only when the step needs it; every symbol
defined with its SI unit; analytical results, numerical simulations and
physical validation clearly distinguished; original explanations, numbers,
exercises and code; external references used for scope, never copied. The
tutor asks for a prediction before revealing a result, and a module counts as
demonstrated only after independent work.

## 2. The standard lesson format (`format: aipe-lesson-v2`)

Copy `templates/lesson-template.md`. A standard lesson is a Markdown file with:

1. a single `# Title` first line (no YAML front matter; metadata lives in the
   catalogue);
2. the `> Module … / > Suggested time …` block and an opening paragraph;
3. exactly these thirteen `##` sections, in order:
   Learning Objectives · Prerequisites · Physical Intuition · Fundamental
   Principles · Mathematical Derivations · Worked Examples · Numerical or
   Simulation Lab · Parameter Exploration · Common Misconceptions · AI Tutor
   Exercises · Knowledge Assessment · Academic References · Further Learning.

Conventions:

- British English; 2,000–3,500 words of prose plus equations and code.
- Mathematics in kramdown/MathJax form: `$$ … $$` for display and inline.
- In this standard format (not a rule of the repository; see 2a): no images, Liquid tags or mermaid inside lessons (the website renders them
  with kramdown); text diagrams go in fenced code blocks.
- Relative repository links: labs as `../../../labs/<domain>/<file>.py`,
  other lessons by repository path. The website rewrites lesson links to site
  URLs and other repository links to GitHub.
- Worked-example numbers equal the lab's default output.
- Knowledge Assessment: at least six questions, answers in a
  `<details><summary>Answers</summary>…</details>` block, and a sentence saying
  which questions must be solved independently.
- Academic References: each course as `MIT <number> — <official title> (<Term
  Year>)` and its official URL, taken from the `verified` block of
  `references/mit-ocw-catalogue.json`, then the fixed non-affiliation
  paragraph. The build fails if a cited course's URL is missing from the text.

Existing v0.1 material (stage outlines, the Chinese first lesson, the migrated
buck tutorial) keeps `format: legacy`; improve it in place or write a new
standard lesson next to it rather than deleting it.

## 2a. The picture-first lesson format (`format: aipe-lesson-v3`)

People read pictures faster than text. A picture-first lesson is led by its
figures and keeps the text short. Copy `templates/lesson-template-visual.md`;
the module "Three-phase inverter and modulation"
(`curriculum/power-electronics/ac-dc-and-dc-ac/`) is the worked model. The
rule "no images" of the standard format does not apply here.

Sections, in this order (Chinese headings in brackets):

1. `What you will be able to do` (学完能做什么): three lines at most.
2. `The key picture` (核心图): one figure.
3. Four to six idea sections with free headings, each built around exactly one
   figure with alternative text and a caption line (`*Figure N. ...*`, `*图 N　...*`).
4. `Worked example` (算例), `Try it` (动手试试), `Check yourself` (自测: five
   questions, five worked answers inside `<details>`), `Where AIPE uses this`
   (AIPE 中的应用), `Sources` (参考资料).

Rules the build enforces (`scripts/build_catalogue.py`): the sections above;
one figure per idea section, a vector image under `assets/`, the Chinese
edition of the figure in a Chinese lesson; five questions with answers; at most
three sentences per paragraph; 450 to 900 English words (550 to 1500 Chinese
characters) outside captions, code, mathematics blocks and questions, the aim
being 600 to 900; a lab; paired `$$` delimiters; at most 15 numbers in the
worked example.

The worked example is short on purpose. A reader can follow about a dozen
numbers; forty turn the example into a table. Keep the numbers that carry the
argument, aim for 12 to 15, and leave the rest to the lab, which prints them
all. The build counts every distinct number with a decimal point or at least
two digits, wherever it stands in the section; list markers and single digits
are not counted. A fraction or a multiple written in words ("about a seventh
of it", "nine times", "七分之一") is counted like a number: the limit is about
what a reader has to hold, not about digits. Where the reader needs a quantity
to follow a step, give it as a number with its unit; where they do not, leave
it out, and do not paraphrase it. If an example cannot be followed within the
limit, drop a step and let the lab print it.

Rules a test of the module enforces (see `tests/test_inverter_lessons.py`):

- From the objectives to the end of the worked example, captions included,
  every number is either formatted by the test from what the lab computes now,
  or a stated given of the design that the test lists (`GIVEN`: an angle, a
  round figure, an assumed parameter). Nothing else may appear, so a value the
  lab no longer computes cannot stay in the text. Never type a result by hand.
- The worked example quotes several lab values with their units, and what one
  language edition quotes the other quotes too.
- Both editions have the same sections, figures, display equations, commands
  and numbers.
- Figures are drawn by a script in `scripts/` (standard library, deterministic)
  and committed with it: original drawings only, nothing traced or redrawn from
  a book, paper, datasheet or website, no generated artwork, no maker logos.
  Follow the AIPE figure style (`scripts/figure_style.py`): light only,
  no frame or background, ink and secondary ink for all text, series colours in
  fixed order (phase a blue, b orange, c green in every figure, violet for a
  fourth quantity), dashed secondary ink for reference lines, one accent for the
  element the figure is about, a title that states the finding and a subtitle
  that says what is plotted and in which units. Emit each figure twice,
  `<name>.svg` (shown 720 px wide) and `<name>.narrow.svg` (about 290 px, the lesson column of a 390 px phone), with text
  between 11 and 15 px at those widths; the lesson links `<name>.svg`. Give each
  a `<title>` and a `<desc>`, and no script or external file.
- A figure may be stepped through on the website where moving one quantity is
  the idea of the section: one parameter, at most twelve steps, at most two
  such figures per lesson. The figure script draws a complete static frame for
  every step on one canvas (`Figure(..., fixed=True)`), with the axes and the
  layout held still, and writes the manifest `<name>.interactive.json` through
  `scripts/interactive_figures.py`; the plain `<name>.svg` is the default step
  and stays the picture the lesson links. Every number of a frame or a
  read-out comes from the lab and is asserted by a test, and the caption says
  in one clause that the figure can be changed on the website. The contract is
  in `docs/website-integration.md`.
- Where an AIPE tool does the calculation, the lab compares itself with that
  tool installed from its release tag (`requirements-labs.txt`) and reports the
  differences; without the tool or without ngspice it says which part it
  skipped. Claim only what the tool's documentation at that tag says.

Before a module is shown, a reader who did not write it re-derives every
formula and recomputes every number from the lesson text alone and looks for
what would mislead a good student: sign conventions, line-to-line against
phase, peak against RMS, the definition of every index, the factors 2/3,
sqrt(2) and sqrt(3). Record what was found and what was changed in the pull
request.

A Chinese edition written with machine help and not yet read by a person is
recorded as `translation_status: machine-translation`, and a lesson its owner
has not yet approved as `status: draft`.

## 2b. The curriculum map

`curriculum/map.json` gives, for every subject, the teaching order of its
modules with the reason for that order and, inside each module, the order of
its lessons. A lesson there is a catalogue record or one of two kinds of map
entry: `article` (a technical article on the AIPE website: address, one-line
learning objective, prerequisites; linked, never copied) or `planned` (not
written yet; no address, never shown as available). Run
`python scripts/build_curriculum_map.py`; it refuses a module placed before a
requirement of the same subject, a lesson placed before its prerequisite, and
anything missing or placed twice. When a planned lesson is written, add its
catalogue record and replace the map entry by the catalogue slug.

## 3. The catalogue record

Add one object to `curriculum/catalogue.json` (schema: `schemas/lesson.schema.json`).

| Field | Meaning |
| --- | --- |
| `slug` | stable id and URL segment; never change it once published |
| `domain`, `track`, `module` | taxonomy ids; the module must belong to the track and the track to the domain; `module` may be `null` only for `stage` and `guide` overviews |
| `covers` | further modules taught at introductory depth |
| `concept` | language-independent key shared by translations; one record per language per concept |
| `language` | `en` or `zh-CN`; `translation_status` is `original`, `reviewed-translation` or `machine-translation` |
| `type` | `lesson`, `tutorial`, `lab`, `guide` or `stage` |
| `status` | `outline` (planned coverage), `draft` (complete enough to study with care), `available` (ready) |
| `format` | `aipe-lesson-v2`, `aipe-lesson-v3` (picture-first) or `legacy` |
| `prerequisites`, `next` | lesson slugs, cross-domain allowed, acyclic |
| `labs` | lab scripts the lesson uses (`labs/**/*.py`, must exist) |
| `academic_references` | ids from `references/mit-ocw-catalogue.json` |
| `tools` | open-source tools are the core path; proprietary tools must be `optional: true` |
| `references` | repository reference files or https URLs |

Then run `python scripts/build_catalogue.py` and the tests. Also add the lesson
to the right learning path stage in `curriculum/taxonomy.json` if it belongs to
one.

## 4. The lab contract

Labs are the reproducible half of a lesson. Mirror `labs/buck_open.py`:

- Python 3.10+, standard library only for calculations; matplotlib only behind
  an optional `--plot` flag with a lazy import and a graceful message.
- Module docstring: purpose, inputs with SI units, assumptions, outputs,
  validation checks, limits of the model, reproduction commands.
- Results are dicts; physical quantities are `{"value": x, "unit": "A"}`; include
  `model`, `validation_status` (`analytical-example` or `numerical-simulation`),
  `assumptions` and `limitations`.
- Validation: `ValueError` with a specific message for non-finite, non-positive
  or inconsistent inputs; never emit NaN or infinity; the CLI prints
  `error: …` to stderr and exits with code 2.
- Deterministic, SI units, default run under 3 seconds, JSON output.
- Tests in `tests/test_lab_<name>.py` (unittest): default values, trends,
  limiting cases, invalid inputs, a CLI smoke test and a CLI failure case.
- A passing lab is a model result. Say so in the lesson; it is not hardware
  validation.

## 5. Translations

Write the translation as a separate record with the same `concept`, its own
slug (the v0.1 convention appends `-zh`), its own source file and
`translation_status`. Never mix languages inside one lesson. The website shows
"also available in …" only for recorded pairs.

## 6. Status discipline

- `available` requires: standard format or a complete legacy lesson, a working
  lab or equivalent practical calculation, a self-assessment, and reviewed
  numbers.
- `draft` is complete enough to study with care; say what is missing in the
  text.
- `outline` is planned coverage; the website shows it as an outline and the
  tutor labels its own practice as tutor-generated.
- Modules with no lesson are `planned`; do not create empty lessons to change
  that.

## 7. Review checklist

- [ ] Thirteen sections, in order, exact headings; title line; no front matter.
- [ ] Every symbol defined with units; intuition before equations.
- [ ] Worked examples recomputed independently and equal to the lab output.
- [ ] Lab runs with defaults, rejects invalid inputs, tests pass on Windows and Linux.
- [ ] Analytical / numerical / hardware validation clearly distinguished.
- [ ] Misconceptions (≥4), tutor exercises that ask first, assessment (≥6) with
      withheld answers and an independence statement.
- [ ] Academic References from verified data with the non-affiliation paragraph;
      no copied external text, figures or problems.
- [ ] Catalogue record complete; `python scripts/build_catalogue.py --check` and
      `python -m unittest discover -s tests` pass.
