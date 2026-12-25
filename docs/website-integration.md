# Website integration

The AIPE website (<https://aipel.co.uk/academy/>, repository
`FulongLi/Spirit-Connect-AIPE-Labs`) is a presentation layer. AIPE Academy is
the single source of truth for lessons, topics, prerequisites and academic
references; nothing educational is maintained twice.

## What the website consumes

| Academy file | Website use |
| --- | --- |
| `generated/lessons.json` | one page per lesson at `/academy/<domain>/<slug>/`, with status, type, time, prerequisite and next links, module, canonical GitHub source, lab links, translations and cited reference ids |
| `generated/knowledge-graph.json` | the interactive knowledge graph (`_data/knowledge_graph.yml` is generated from it; website-owned links per topic come from `_data/knowledge_graph_resources.yml`) and `_data/academy_graph.json` for learning paths |
| `generated/academic-references.json` | `_data/academic_references.json`, rendered as an external "Academic references" panel on every lesson that cites a course |
| lesson Markdown sources and `assets/` | page bodies and teaching assets, hash-checked against the catalogue |

The four website subjects are the four Academy domains (`foundations`,
`power-electronics`, `power-systems`, `renewable-energy`). The website's
former `renewables` key and URLs redirect to `renewable-energy`.

## How a refresh works

1. Merge the Academy change (or push it to a fork) so it exists at an
   immutable commit with a clean tree.
2. In the website checkout:
   ```sh
   python -m pip install -r requirements-dev.txt
   python tools/sync_ecosystem.py --registry ../AIPE-Registry --academy ../AIPE-Academy
   python tools/hub_data.py --write
   python tools/sync_ecosystem.py --check
   python tools/hub_data.py --check
   python tools/content_data.py --check
   python -m unittest discover -s tests -v
   ```
3. Place any new lesson URL in `_data/academy.yml` (the ordered lesson list of
   its subject) and, for a lab, in `_data/hub.yml`; the knowledge graph needs
   no edit because its topics and lesson attachments are generated.
4. Review the diff: `_data/ecosystem-lock.json` records the Academy repository,
   checkout repository, commit, catalogue/graph/reference hashes and every
   generated artifact hash.
5. Open the website pull request. Its CI checks out the pinned Academy
   revision, regenerates the pages, builds Jekyll and verifies every lesson
   URL, the four subject pages in both languages, the redirects, the canonical
   source links and the academic references panels.

Builds never follow an unpinned branch, and retiring a generated URL requires
a reviewed redirect; the sync refuses to drop one silently.

## What changes for the website with the curriculum map and the picture-first module

Nothing reaches the website until its own repository re-pins this one and runs
the sync. The sync of the website at revision
`FulongLi/Spirit-Connect-AIPE-Labs` read on 2026-12-24 accepts this repository
as it is (catalogue schema 0.2.0 unchanged; checked by running its
`make_plan` and a Jekyll build in a scratch copy, not by its CI). The website
session then has to decide and do the following; none of it is done here:

- **Fifth subject.** `generated/knowledge-graph.json` now has the domain
  `machines-and-drives` (order 4; `renewable-energy` is 5). `_data/academy.yml`
  needs a fifth stage, a subject page in both languages and a colour; the
  website's tests that expect four subjects need the same change.
- **Ten new lesson pages** under `/academy/power-electronics/` (five English,
  five `-zh`), to be placed in the Power Electronics stage of
  `_data/academy.yml`. Their figures arrive as
  `assets/academy/power-electronics/three-phase-inverter/*.svg`; they are
  static images that pass the sync's checks.
- **Twelve more lesson pages** from the modules `pe.devices` and
  `pe.gate-driving` (six English, six `-zh`), also under
  `/academy/power-electronics/`. Their figures arrive as
  `assets/academy/power-electronics/devices-and-gate-driving/*.svg`, in the same
  style and with the same narrow twins as those of the inverter module.
- **Ten more lesson pages** from the modules `pe.losses` and `pe.thermal`
  (five English, five `-zh`), also under `/academy/power-electronics/`. Their
  figures arrive as `assets/academy/power-electronics/losses-and-thermal/*.svg`,
  again with narrow twins. In `curriculum/map.json` these two modules now come
  directly after the inverter module, because their lessons are worked on its
  switch positions.
- **Narrow editions for the Buck tutorial.** The three migrated figures of
  `buck-converter` (`assets/migrated/buck/*.svg`) now have `<name>.narrow.svg`
  twins, drawn in the shared figure style by `scripts/build_buck_figures.py`.
  The wide files are unchanged, so their recorded hashes still hold.
- **Curriculum map.** `generated/curriculum-map.json` is new and not read by
  the sync. It is the data for showing the 34 articles and the planned lessons
  inside the learning paths; `generated/lessons.json` deliberately still lists
  only lessons whose source is in this repository.
- **Showing the map.** Each article record carries its address, its source path in the website repository and the same for its Chinese twin. When the map is rendered, show what exists first: a state line per module (as in `generated/curriculum-map.md`: "N of M lessons written") and the planned lessons folded or in secondary ink.
- **Figures.** A lesson links `<name>.svg`, the wide edition (720 px). Next to it lies `<name>.narrow.svg` (sized for the 290 px the lesson column measures on a 390 px phone, with text of 11 to 13 px there; same drawing), which the sync does not copy today because no lesson links it. The sync should copy the narrow twin of every figure it copies and serve it below 600 px, for example by turning the image into `<picture><source media="(max-width: 600px)" srcset="....narrow.svg"><img ...></picture>`. Until then a phone shows the wide edition scaled down, with text of about 6 px. Contract: the narrow file has the name of the wide one with `.narrow` before `.svg` (also for `.zh-CN`); the sync should treat it as optional per figure and fall back to the wide file, although this repository's build requires it for picture-first lessons; both files carry the same `<title>` and `<desc>`, and the Markdown alternative text applies to both. The figures carry their style inside the file (they are images, so `assets/figures.css` cannot reach them); block diagrams are SVG with a narrow edition, not HTML.
- **Answers.** The self-check answers of a picture-first lesson sit in a `<details>` element. Its content is Markdown (a numbered list with inline mathematics, a blank line after the summary line and before the closing tag, no nested HTML) and must be rendered as Markdown, which kramdown does not do inside an HTML block by itself.
- **Mathematics.** No lesson source has a bare `|` inside `$$ ... $$`: kramdown would read the line as a table row. Absolute values are written `\lvert ... \rvert`; `scripts/build_catalogue.py` refuses a source that breaks this.
- The lessons are `draft` and their Chinese editions `machine-translation`
  until the owner has read them.

## What changes for the website with the curriculum structure revision

No lesson was added or removed, and no URL, source path or id of a domain, track or module changed. What a refresh will see:

- **One lesson changed module.** `dq-frame-and-current-loop` and its `-zh` twin now belong to module `pe.control`, track `modelling-and-control` (they were in `pe.inverters`, track `ac-dc-and-dc-ac`). A page that lists lessons by module or track shows them in the new place. The stage outline `converters` is now attached to `pe.buck` (it was on `pe.topologies`).
- **Teaching order.** The order of the power-electronics modules in `generated/curriculum-map.json` changed. In `generated/knowledge-graph.json` the stages of the seven-stage path changed with it: their modules, the order of their lesson lists, the titles of stages 02 and 03, and stage 06 now also holds the three reading modules. Every module of Foundations and Power Electronics is in exactly one stage, and the stages are consecutive pieces of the map order.
- **Tracks.** The `order` of a power-electronics track is now the place where the map first reaches one of its modules. A track is not a consecutive piece of the map, so listing by track and then by module does not give the teaching order; use the map or the stages for that.
- **Graph edges.** `requires` changed on five modules: `pe.topologies`, `pe.devices`, `pe.emi-pcb`, `pe.losses`, `pe.inverters` (which now also requires `ps.three-phase`).
- **Planned lessons.** The map holds 53 planned entries, where there were 99. Fifty-seven were taken out and are listed in `docs/roadmap.md`, with the lesson that replaces them or as deferred; eleven were added. What stays planned is the power-electronics course, the Foundations it needs, and four lessons on grid-connected converters.
- **Deferred subjects.** Each subject of `generated/curriculum-map.json` now carries `plan`: `active`, `partly-deferred` or `deferred`, and `modules_deferred`, the number of its modules that hold nothing; each module carries `deferred` (true when it holds no lesson of any kind). Electric Machines and Drives is `deferred` (all eleven modules), Power Systems and Renewable Energy are `partly-deferred` (twelve of fifteen and ten of eleven). The build refuses a `plan` that the modules contradict. Show a deferred subject as one line, and the deferred modules of a partly deferred subject as one line under it, as `generated/curriculum-map.md` does; do not show a row of empty modules. `generated/knowledge-graph.json` still gives these modules the status `planned`, which there means "no lesson attached".
- **Articles and planned lessons that moved.** In the map, the articles `three-phase-dq-modelling` and `sst-dc-ac-output-stage` are now placed in `pe.control`, and the planned `transformer-design-for-converters` in `pe.isolated`.
- **Lesson records.** `next` changed on eight records and `sha256` on the 32 picture-first lesson files, whose worked examples are shorter (15 numbers at most) and whose navigation lines at the foot follow the new order. The five stage outline pages `components`, `converters`, `dynamics-and-control`, `practical-design` and `systems-applications` changed too: the first two have a new level-one title, and each now opens with the modules of its stage.
- **Figures.** The four files `t5-pessimism*.svg` changed in one label. No other figure changed, and nothing changes in how a page is rendered.

## What changes for the website with the foundations and the switching cell

Ten lesson pages are new (five English, five `-zh`), all `draft`, the Chinese editions `machine-translation`:

- under `/academy/foundations/`: `rates-areas-and-first-order-equations`, `capacitors-inductors-and-rc-rl-transients`, `periodic-waveforms-average-rms-and-harmonics` and `phasors-impedance-and-ac-power`. Their figures arrive as `assets/academy/foundations/storage-and-waveforms/*.svg`, a folder under a domain that had no figures before;
- under `/academy/power-electronics/`: `switching-cells-and-steady-state-balance`, the first lesson of the power-electronics course. Its figures arrive as `assets/academy/power-electronics/switching-cell/*.svg`, and two of them are interactive (below).

**Long inline code on a phone.** The header line of a lesson names its lab as inline code. A path without a hyphen, such as `labs/foundations/storage_transients.py`, offers the browser no place to break, and in a scratch build of the website (its revision read on 2026-12-24) the four foundation pages came out 18 to 47 px wider than a 390 px phone for that reason alone. The lesson pages need `overflow-wrap: anywhere` on inline code; with it the scratch build has no horizontal overflow on any of the ten pages. Code blocks scroll inside their own box and are not affected.

The five lessons were `planned` entries of the map and are now lessons, so the map holds 48 planned entries. `next` changed on `dc-circuit-fundamentals`, and `prerequisites` on `the-ideal-switch-and-real-devices` and its `-zh` twin. Stage 01 and stage 02 of the seven-stage path list the new lessons.

## Interactive figures

Some figures of a picture-first lesson can be stepped through on the website: one parameter, a few steps, and a complete picture for each step. The rule is **frames, not data**. This repository draws every step as a finished static SVG in the shared figure style, with the axes and the layout held still so that only the content moves. The website draws nothing and computes nothing: its viewer exchanges the picture and shows the texts of the step.

**Files.** An interactive figure lies beside the plain figure, which stays what it was: the picture the lesson's Markdown links, the print version, and what a reader sees without script.

| File | What it is |
| --- | --- |
| `<figure>.svg` | the plain figure; it is also the frame of the default step |
| `<figure>.fNN.svg` | the frame of step NN (counted from 01) for every other step; there is no `fNN` file for the default step |
| `<figure>.interactive.json` | the manifest |

Every frame has the twins of a plain figure: `.narrow.svg`, and `.zh-CN.svg` with `.zh-CN.narrow.svg` where the plain figure has a Chinese twin. A lesson's Markdown never links a frame or a manifest; a figure is interactive when `<figure>.interactive.json` exists beside the picture the lesson links. The sync has to copy the manifest and every frame it names, in all their twins, next to the plain figure.

**Manifest.** It is validated against [`schemas/interactive-figure.schema.json`](../schemas/interactive-figure.schema.json), a flat schema without references to other files, at a path that will not move. It holds:

- `schema_version` (`1.0`) and `figure`, the name of the plain figure without `.svg`;
- `languages`: `["en", "zh-CN"]` or `["en"]`, as the plain figure has a Chinese twin or not;
- `parameter`: an `id`, a `label` per language, and a `kind`. `range` is a quantity with ordered values, shown as a slider; the values need not be evenly spaced, so the slider moves over the step indices and shows the value as text. `steps` is a set of named states, shown as buttons;
- `default`: the index of the step the plain figure shows;
- `steps`, in order. Each has `frame` (a file name without `.svg`; the viewer adds `.narrow` and `.zh-CN` as it does for a plain figure), `value` (the parameter value or the name of the state), `alt` (one short sentence that says what this step shows) and at most three `readouts`, each a `label` and a `value`.

Every text is an object with one entry per language of the manifest, and every text is finished: a value comes formatted with its unit, and a page formats no number.

**Language.** An interactive figure follows its plain figure. Where `<figure>.zh-CN.svg` exists, Chinese frames of every step are required, wide and narrow, and the build refuses a partial set. English frames stand in for Chinese ones only where the plain figure itself has no Chinese twin, and then the manifest names `en` alone.

**Limits, checked here before the website sees a file.**

- One parameter per figure, at most twelve steps, at most three read-outs per step, at most two interactive figures per lesson.
- Within a language all wide frames have one `viewBox` and all narrow frames have one, so the page does not move when the picture is exchanged. The two languages of a figure may differ in height, because a title can wrap differently; a page shows one language.
- A frame is a static image like every other figure: no script, no link, no embedded picture, a `<title>` and a `<desc>`. It is under 60 kB, and the text of a narrow frame is at least 11 px at the 290 px a phone shows.
- Every number a frame or a read-out shows is printed by the lesson's lab and asserted by a test.

`scripts/interactive_figures.py` holds these checks, `scripts/build_catalogue.py` runs them for every lesson, and the figure script (`scripts/build_cell_figures.py` for the pilot) writes the frames and the manifest and refuses a stale file under `--check`.

**What the website does.** One generic viewer for every interactive figure: a slider or a row of buttons with the value and the read-outs as text, operable from the keyboard, no autoplay, and the plain figure when script is off. The sync validates the manifest against the schema and writes it into the page; the `.interactive.json` it serves stays byte-identical to the file here.

**The pilot.** Two figures of `switching-cells-and-steady-state-balance`, in `assets/power-electronics/switching-cell/`:

| Figure | Kind | Steps | Default |
| --- | --- | --- | --- |
| `c1-states` | `steps` | upper switch on, lower switch on | upper switch on |
| `c1-duty` | `range` | duty cycle 10 % to 90 % in nine steps | 50 % |

## URL contract

- Lesson pages: `/academy/<domain>/<slug>/` (English or Chinese, single-language
  pages; the language switch leads to the recorded translation or to the other
  language's Academy entry point).
- Subject pages: `/academy/<domain>/` and `/zh/academy/<domain>/`.
- Entry points: `/academy/` and `/zh/academy/`.
- Preserved: all eleven v0.1 lesson URLs, the migrated tutorial's blog URL
  `/resources/blog/buck-converter-from-zero-to-everything/`, and
  `/academy/renewables/` (redirect).

## Cross-repository dependency

A website refresh depends on a specific Academy commit, and the Academy's
generated files must be current (`python scripts/build_catalogue.py --check`).
Document the Academy commit and pull request in the website pull request, and
vice versa.
