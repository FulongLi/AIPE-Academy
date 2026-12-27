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

## What changes for the website with the drawing kits

No lesson was added or removed and no address changed. What a refresh will see:

- **Redrawn figures.** The schematics and block diagrams of the written lessons are drawn again through `scripts/schematic_kit.py` and `scripts/block_kit.py`, so the files and their hashes change: `c1-cell`, `c1-states` (with its frame `f02`), `c1-boost`, `l1-bridge-state`, `l1-pole-voltage`, `l1-voltage-definitions`, `l4-commutation`, `l5-loop-block-diagram`, `d3-circuit`, `d4-gate-loop`, `d5-bootstrap-circuit`, `d5-isolated-circuit`, `t3-analogy`, `t3-shared-sink`, `t4-foster`, `t5-loop`, each in its four editions. No schematic or block diagram of a written lesson is drawn by hand any more. They are static images as before and pass the same checks. A block diagram too long for a phone now runs top to bottom in its narrow edition, so a narrow file can be taller than its wide twin is wide.
- **The Buck tutorial.** `assets/migrated/buck/circuit-buck.svg` and `feedback-loop.svg` are no longer the migrated files: both are drawn here, wide and narrow. `references/website-migration.json` gives for each the hash of the file as it is now (`sha256`), the hash of the migrated original (`migrated_sha256`) and a note (`redrawn`). `buck-waveforms.svg` and the two downloads are as migrated.
- **The map.** Seven planned lessons were added (55 planned entries): `complex-numbers-for-ac-circuits`, `measuring-voltage-current-and-time`, `current-and-voltage-sensing`, `buck-boost-converter-fundamentals`, `flyback-converter-fundamentals`, `dual-active-bridge-fundamentals`, `llc-gain-curve-fundamentals`. The planned entry `grounding-shielding-and-measurement` is now `grounding-and-shielding`; it was never a page.
- **Third-party material.** `THIRD_PARTY_NOTICES.md` is new: the circuit symbols come from a CC0 sheet, and the notice records where from.

## What changes for the website with the practice lessons and the design review

Ten lesson pages are new under `/academy/power-electronics/` (five English, five `-zh`), all `draft`, the Chinese editions `machine-translation`: `from-schematic-to-prototype`, `measuring-efficiency-and-loss`, `precharge-and-converter-protection` and `insulation-creepage-and-clearance` (module `pe.practical`), with figures in `assets/academy/power-electronics/prototype-and-measurement/*.svg` (prefixes `p1-`, `p4-`, `p5-`, `p6-`), and `converter-specification-to-design-review` (module `pe.applications`), with figures in `assets/academy/power-electronics/design-review/*.svg` (prefix `a1-`) and its source in the new folder `curriculum/power-electronics/systems-integration/`. One figure of each lesson is interactive: `p1-energy`, `p4-instrument`, `p5-energy`, `p6-slot` and `a1-review`.

The five were `planned` entries of the map and are now lessons; stages 05 and 06 of the seven-stage path list them. These are practice lessons: every figure is a calculation or a model and says so, and no page should present them as laboratory results or as compliance guidance.

## What changes for the website with modelling and the first control lessons

Eight lesson pages are new under `/academy/power-electronics/` (four English, four `-zh`), all `draft`, the Chinese editions `machine-translation`: `averaging-and-the-buck-small-signal-model`, `design-oriented-analysis-of-transfer-functions` (module `pe.modelling`), `voltage-mode-control-and-compensator-design` and `current-mode-control` (module `pe.control`). Their figures arrive as `assets/academy/power-electronics/modelling-and-control/*.svg` (prefixes `m1-`, `m2-`, `k1-`, `k2-`). Five of them are interactive, with frames and a manifest as described below: `m1-bode`, `m2-bode`, `k1-loop-gain`, `k1-load-step` and `k2-ramp`.

The four were `planned` entries of the map and are now lessons. `next` changed on `electro-thermal-iteration` and its `-zh` twin, which now lead to the first of them; the last of them leads to `dq-frame-and-current-loop`. Stage 04 of the seven-stage path lists the new lessons. Two prerequisites that the map names are left out of the records until the Foundations lessons they point to exist: `transfer-functions-and-bode-plots` and `feedback-loop-gain-and-stability-margins`.

## What changes for the website with the later control lessons, simulation and board cooling

Ten lesson pages are new under `/academy/power-electronics/` (five English, five `-zh`), all `draft`, the Chinese editions `machine-translation`: `input-filter-design-and-loop-interaction`, `cascaded-loops-limits-and-anti-windup` and `digital-control-sampling-and-delay` (module `pe.control`; figures `k3-`, `k4-`, `k5-` in `assets/academy/power-electronics/modelling-and-control/`), `switching-simulation-with-ngspice` (module `pe.simulation`; figures `s1-` in `assets/academy/power-electronics/simulation/`) and `pcb-cooling-of-surface-mount-devices` (module `pe.thermal`; figures `t6-` in `assets/academy/power-electronics/board-cooling/`). Interactive: `k3-impedances`, `k4-separation`, `k4-windup`, `k5-delay`, `s1-settling` and `t6-area`.

The five were `planned` entries of the map and are now lessons. The control lessons now follow one another without a gap, from `averaging-and-the-buck-small-signal-model` to `dq-frame-and-current-loop`, and `next` on the lessons between them changed accordingly. The simulation lesson shows a netlist in a code block; it was run with ngspice 42 while the lesson was written, and the page should not suggest that the website runs it.

## What changes for the website with the boost converter, the equivalent circuit and capacitors

Six lesson pages are new (three English, three `-zh`), all `draft`, the Chinese editions `machine-translation`, all under `/academy/power-electronics/`: `steady-state-equivalent-circuit-and-efficiency` (module `pe.topologies`), `capacitors-in-power-converters` (`pe.passives`) and `boost-converter-fundamentals` (`pe.boost`). Their figures arrive as `assets/academy/power-electronics/dc-dc-steady-state/*.svg`, with narrow twins.

- **Four more interactive figures**, all of kind `range`, to the contract below: `e1-ceiling` (duty cycle, nine steps), `k1-ripple` (series resistance of a capacitor, six steps, unevenly spaced), `k1-lifetime` (ambient temperature, seven steps) and `b1-duty` (duty cycle, seven steps). `k1-ripple` and `k1-lifetime` belong to one lesson. Nothing in the contract changed.
- `b1-circuit` and `e1-circuit` are circuit diagrams drawn with the schematic kit, like every schematic of the course.
- The three lessons were `planned` entries of the map and are now lessons, so the map holds 52 planned entries. `next` changed on `switching-cells-and-steady-state-balance`, `conduction-and-switching-behaviour` (and their `-zh` twins) and `buck-converter-fundamentals`. The text of the switching-cell lesson changed in its last section (what AIPE Electrical Design computes) and in its navigation line, so its `sha256` changed. Stage 02 and stage 03 of the seven-stage path list the new lessons.

## What changes for the website with diodes, device structure and safe operating area

Six more lesson pages (three English, three `-zh`), all `draft`, the Chinese editions `machine-translation`, under `/academy/power-electronics/`, all in module `pe.devices`: `power-diodes-and-reverse-recovery`, `mosfet-and-igbt-structure` and `safe-operating-area`. Their figures arrive as `assets/academy/power-electronics/devices-inside/*.svg`, with narrow twins.

- **Three more interactive figures**, all of kind `range`: `d4-switch` (rate of rise of the current, five steps, unevenly spaced), `s4-resistance` (rated voltage, five steps, unevenly spaced) and `a4-derating` (case temperature, six steps).
- **Two cross-sections of a device cell** (`s4-cell`, `s4-igbt`) are schematic drawings of layers made by the figure script; they are not circuit diagrams and do not wait for the drawing kit.
- The three lessons were `planned` entries of the map and are now lessons, so the map holds 49 planned entries. `next` changed on `conduction-and-switching-behaviour` and its `-zh` twin, whose navigation line changed with it, as did that of `capacitors-in-power-converters`. Stage 02 of the seven-stage path lists the new lessons.

## What changes for the website with inductor design, magnetic losses and the transformer

Six more lesson pages (three English, three `-zh`), all `draft`, the Chinese editions `machine-translation`, under `/academy/power-electronics/`: `inductor-design-step-by-step` and `core-loss-and-winding-loss` in module `pe.magnetics`, `transformer-design-for-converters` in module `pe.isolated`. Their figures arrive as `assets/academy/power-electronics/magnetics/*.svg`, with narrow twins.

- **Two source folders are new**: `curriculum/power-electronics/magnetics-design/` and `curriculum/power-electronics/isolated-and-resonant/`, named after their tracks. The lesson URLs do not contain the folder.
- **Three more interactive figures**, all of kind `range`: `i1-gap` (air gap, eight steps, unevenly spaced, the designed gap as default), `m1-diameter` (wire diameter, seven steps, unevenly spaced) and `t1-turns` (primary turns, six steps, unevenly spaced).
- `t1-model`, the equivalent circuit of the transformer, is drawn with the schematic kit. The sections through the core and the winding windows (`i1-core`, `i1-window`, `t1-window`) are scale drawings made by the figure module, not circuit diagrams.
- The three lessons were `planned` entries of the map and are now lessons, so the map holds 46 planned entries. `next` changed on `dead-time-miller-turn-on-and-protection` and its `-zh` twin, whose navigation line now leads to the inductor lesson. Stage 03 of the seven-stage path lists the two magnetics lessons and stage 06 the transformer lesson.
- `requirements-labs.txt` gained AIPE Magnetics Design at v0.8.0, which the lab of the loss lesson compares itself with when it is installed.

## What changes for the website with rectifiers, the single-phase inverter, filters and multilevel inverters

Ten more lesson pages (five English, five `-zh`), all `draft`, the Chinese editions `machine-translation`, under `/academy/power-electronics/`: `diode-rectifiers-single-and-three-phase` and `power-factor-correction-boost-rectifier` in module `pe.rectifiers`; `single-phase-inverter-and-pwm`, `output-filters-l-lc-lcl` and `multilevel-inverters` in module `pe.inverters`. Their figures arrive as `assets/academy/power-electronics/rectifiers-and-inverters/*.svg`, with narrow twins.

- **Five more interactive figures**, all of kind `range`: `r2-single` (capacitor, seven steps), `p2-ripple` (load, six steps), `v2-ripple` (modulation index, five steps, the design point among them), `f2-damping` (damping resistor, six steps, the first without a resistor, where one read-out is the word "unbounded") and `n2-modulation` (modulation index, five steps). All are unevenly spaced.
- **Five circuit diagrams** drawn with the schematic kit: `r2-circuits`, `p2-circuit`, `v2-bridges`, `f2-filters` and `n2-leg`. In the narrow edition `r2-circuits`, `v2-bridges` and `f2-filters` stack their circuits, and `p2-circuit` is drawn in two rows joined by the terminals *a* and *b*.
- The five lessons were `planned` entries of the map and are now lessons, so the map holds 41 planned entries. `next` changed on `core-loss-and-winding-loss` and `inverter-device-and-dc-link-currents` (and their `-zh` twins); the navigation lines of `inverter-device-and-dc-link-currents` and `two-level-inverter-switching-states` changed with the order. Stage 03 of the seven-stage path lists the new lessons.

## What changes for the website with the dual active bridge and soft switching

Four more lesson pages (two English, two `-zh`), `draft`, the Chinese editions `machine-translation`, under `/academy/power-electronics/`: `dual-active-bridge-fundamentals` in module `pe.isolated` and `soft-switching-zvs-and-zcs` in module `pe.resonant`. Their figures arrive as `assets/academy/power-electronics/dual-active-bridge/*.svg` and `assets/academy/power-electronics/soft-switching/*.svg`, with narrow twins.

- **Two more interactive figures** of kind `range`: `x1-waveforms` (phase shift, nine steps, unevenly spaced, the design point of 22.5 degrees among them) and `z1-transition` (inductor current, seven steps, unevenly spaced). Below the least current the curve of `z1-transition` stops short of the rail, and the read-outs give the voltage left and the energy lost if the switch turned on at that instant.
- The narrow edition of `x1-circuit` draws the two bridges in two rows joined by the terminals *a* and *b*.
- The two lessons were `planned` entries of the map and are now lessons, so the map holds 39 planned entries. `next` changed on `transformer-design-for-converters` and its `-zh` twin, whose navigation line now names the dual active bridge before the article on the website. Stage 06 of the seven-stage path lists both lessons.
- The lab of the dual active bridge compares itself with AIPE Electrical Design (already in `requirements-labs.txt`) where that tool is installed.

## What changes for the website with the flyback converter

Two more lesson pages (English and `-zh`), `draft`, the Chinese edition `machine-translation`: `flyback-converter-fundamentals` in module `pe.isolated`, under `/academy/power-electronics/`. Its figures arrive as `assets/academy/power-electronics/flyback/*.svg`, with narrow twins.

- **One more interactive figure** of kind `range`: `y1-waveforms` (load current, six steps, unevenly spaced; the lowest steps are in discontinuous conduction).
- The lesson was a `planned` entry of the map and is now a lesson, so the map holds 38 planned entries. `next` changed on `transformer-design-for-converters`, and `prerequisites` on `dual-active-bridge-fundamentals` (and their `-zh` twins); their navigation lines follow. Stage 06 of the seven-stage path lists the lesson.

## What changes for the website with the LLC gain curve

Two more lesson pages (English and `-zh`), `draft`, the Chinese edition `machine-translation`: `llc-gain-curve-fundamentals` in module `pe.resonant`, under `/academy/power-electronics/`. Its figures arrive as `assets/academy/power-electronics/llc-gain/*.svg`, with narrow twins.

- **One more interactive figure** of kind `range`: `g1-gain` (load, five steps, unevenly spaced). The gain axis ends at 2.4; the peaks of the two lightest loads lie above it, and their read-outs give the value.
- The lesson was a `planned` entry of the map and is now a lesson, so the map holds 37 planned entries. `next` changed on `soft-switching-zvs-and-zcs` and its `-zh` twin, whose navigation line now names this lesson. Stage 06 of the seven-stage path lists the lesson.

## What changes for the website with the buck-boost converter

Two more lesson pages (English and `-zh`), `draft`, the Chinese edition `machine-translation`: `buck-boost-converter-fundamentals` in module `pe.boost`, under `/academy/power-electronics/`. Its figures arrive as `assets/academy/power-electronics/buck-boost/*.svg`, with narrow twins.

- **One more interactive figure** of kind `range`: `u1-waveforms` (duty cycle, six steps from 0.2 to 0.7, evenly spaced).
- The lesson was a `planned` entry of the map and is now a lesson, so the map holds 36 planned entries. `next` changed on `boost-converter-fundamentals` and its `-zh` twin, whose navigation line now names this lesson before the article on the website. Stage 03 of the seven-stage path lists the lesson.

## What changes for the website with layout, EMI, sensing and probing

Ten lesson pages are new under `/academy/power-electronics/` (five English, five `-zh`), all `draft`, the Chinese editions `machine-translation`: `switching-loops-and-pcb-layout`, `conducted-emi-and-filter-design` and `grounding-and-shielding` (module `pe.emi-pcb`), with figures in `assets/academy/power-electronics/layout-and-emi/*.svg` (prefixes `e1-`, `e2-`, `e3-`), and `current-and-voltage-sensing` and `probing-switching-waveforms` (module `pe.practical`), with figures in `assets/academy/power-electronics/prototype-and-measurement/*.svg` (prefixes `p3-`, `p2-`). One figure of each lesson is interactive: `e1-geometry`, `e2-filter`, `e3-return`, `p3-shunt` and `p2-bandwidth`.

The five were `planned` entries of the map and are now lessons. These are practice lessons: every figure is a calculation or a model and says so, no instrument is imitated, and the assumed limit line of the EMI lesson is no standard's limit; no page should present them as measurements or as compliance guidance.

## What changes for the website with the reading order

No page, address, figure or manifest is new or gone. Three things changed in `generated/lessons.json`:

- **`next` has one meaning: the reading order.** On every picture-first lesson of Foundations and Power Electronics it holds exactly one slug, the picture-first lesson that follows it in `curriculum/map.json` in the same language, and it is empty on the last lesson (`converter-specification-to-design-review` and its `-zh` twin). The order is the same step for step in both languages: the `-zh` record names the `-zh` record. It changed on 46 records; lists that named several lessons "that build on this one" are gone, and that statement is made by `prerequisites` alone. A page may draw its Previous and Next from `next`, from the map (`generated/curriculum-map.json`) or from the last line of the lesson: the three agree, and `tests/test_reading_order.py` holds them together.
- **Four older steps are side entrances**, not part of that order: `first-circuit-zh`, `buck-converter-fundamentals`, `buck-open-lab` and `buck-converter`. No lesson has one of them as its Previous or Next; each keeps one `next` that leads on (`first-circuit-zh` to `dc-circuit-fundamentals-zh`; the buck lesson to its lab, the lab to the tutorial, the tutorial to `boost-converter-fundamentals`). The capacitor lesson and the boost lesson still link the buck reference lesson, in other words than "Next" and "Previous". Stage outlines keep the `next` of the seven-stage path, and `three-phase-fundamentals` and `solar-pv-fundamentals` theirs.
- **`prerequisites`** gained one entry on four records: `diodes-and-transistors-as-switches` on `switching-cells-and-steady-state-balance`, and `magnetic-circuits-and-inductance` on `inductor-design-step-by-step` (and the `-zh` twins).

`sha256` changed on the 56 lesson files whose last line changed: the line now reads `Previous: […](…). Next: […](…).` (`上一课：…。下一课：…。`) in every picture-first lesson, with labels such as "Previous written lesson" and "Next module" gone. Nothing else in a lesson changed.

## What changes for the website with the plans of three further subjects

No page, address, figure or manifest is new or gone. Power Systems, Electric Machines and Drives and Renewable Energy are planned lesson by lesson, and nothing of them is written yet beyond the two reference lessons they had.

- **`generated/curriculum-map.json`.** `plan` is `active` for all five subjects and `modules_deferred` is 0 everywhere. The map holds 51 planned entries: 20 of Power Systems, 16 of Electric Machines and Drives and 15 of Renewable Energy. A planned entry has a title, a one-line objective and prerequisites and no address; it must not be shown as available. The four entries on converters in the grid that were planned before keep their slugs; two of them have a longer title, and their prerequisites follow the new plan. The modules of Renewable Energy stand in a new order (PV systems after tracking, storage before wind).
- **`generated/knowledge-graph.json`.** The tracks of Renewable Energy have a new `order`: energy conversion first, then photovoltaics, storage, wind, and grid integration, which is the order in which the map reaches them. `requires` and `related` changed on seven modules, so that the requirements between modules say what the plans say between lessons: `ps.transformers`, `ps.machines`, `md.synchronous-machines`, `re.pv-systems`, `re.wind`, `re.integration` and `re.hybrid-systems`. The one reversal: the synchronous machine of Electric Machines and Drives now builds on the generator lesson of Power Systems, not the other way round. No module id changed.
- **`generated/lessons.json`.** `next` of `three-phase-fundamentals` is empty: the record no longer leads to the lesson of another subject. It and `solar-pv-fundamentals` are side entrances of their courses, and each will name the first lesson written after it.

The plans themselves (`docs/course-plans/`) and the three running designs (`labs/*/…_design.py`) are not consumed by the website.

## What changes for the website with the lessons of Power Systems

One paragraph per batch of lessons is added here as it is merged.

**Batch 1.** Eight lesson pages are new under `/academy/power-systems/` (four English, four `-zh`), all `draft`, the Chinese editions `machine-translation`: `per-unit-network-and-single-line-diagram` (module `ps.per-unit`) and `lines-and-cables` (`ps.components`), with figures in `assets/academy/power-systems/ac-power-networks/*.svg` (prefixes `ps01-`, `ps02-`), and `three-phase-transformer-connections` (`ps.transformers`) and `synchronous-generator-in-the-network` (`ps.machines`), with figures in `assets/academy/power-systems/machines-and-transformers/*.svg` (prefixes `ps03-`, `ps04-`). Both folders are new, under a domain that had no figures before. One figure of each lesson is interactive: `ps01-shares`, `ps02-length`, `ps03-taps` and `ps04-phasor`. The four were `planned` entries of the map and are now lessons, so the map holds 47 planned entries. `next` of the reference lesson `three-phase-fundamentals` now names `per-unit-network-and-single-line-diagram`; the reference lesson is linked from the Chinese pages with the mark `（英文）`. Every figure is a calculation on the assumed course network and says so; no page should present one as a measurement.

**Batch 2.** Twelve lesson pages are new under `/academy/power-systems/` (six English, six `-zh`), all `draft`, the Chinese editions `machine-translation`: `power-flow-problem-and-bus-admittance` and `newton-raphson-power-flow` (module `ps.power-flow`), `symmetrical-fault-currents`, `symmetrical-components` and `unbalanced-faults` (`ps.faults`) and `overcurrent-protection-and-coordination` (`ps.protection`). Their figures arrive as `assets/academy/power-systems/network-analysis/*.svg`, a new folder (prefixes `ps05-` to `ps10-`). One figure of each lesson is interactive: `ps05-rounds`, `ps06-load`, `ps07-place`, `ps08-unbalance`, `ps09-earthing` and `ps10-grading`. The six were `planned` entries of the map and are now lessons, so the map holds 41 planned entries. The relay law, the pick-up currents, the grading margin, the voltage band and the converter's fault current are assumed values of the course network, taken from no standard; no page should present them as settings to apply.

**Batch 3.** Ten lesson pages are new under `/academy/power-systems/` (five English, five `-zh`), all `draft`, the Chinese editions `machine-translation`: `swing-equation-and-equal-area-criterion` and `voltage-stability-and-the-pv-curve` (module `ps.stability`) and `frequency-control-and-droop` (`ps.grid-control`), with figures in `assets/academy/power-systems/dynamics-and-stability/*.svg` (prefixes `ps11-` to `ps13-`), and `grid-following-converter-and-pll` and `grid-codes-and-fault-ride-through` (`ps.grid-converters`), with figures in `assets/academy/power-systems/modern-grids/*.svg` (prefixes `ps14-`, `ps15-`). Both folders are new. One figure of each lesson is interactive: `ps11-clearing`, `ps12-power-factor`, `ps13-inertia`, `ps14-jump` and `ps15-dip`. The five were `planned` entries of the map and are now lessons, so the map holds 36 planned entries. The lesson on grid codes reproduces no number, table or curve of any code: the characteristics it computes with are assumed values of the course network and are called assumed on the page; no page should present them as requirements.

**Batch 4.** Ten lesson pages are new under `/academy/power-systems/` (five English, five `-zh`), all `draft`, the Chinese editions `machine-translation`: `weak-grids-and-short-circuit-ratio` and `grid-forming-converters` (module `ps.grid-converters`), `low-inertia-systems` (`ps.converter-dominated`), `hvdc-and-dc-distribution` (`ps.dc-grids`) and `microgrid-structure-and-droop-control` (`ps.microgrids`). Their figures arrive in `assets/academy/power-systems/modern-grids/*.svg` (prefixes `ps16-` to `ps20-`). One figure of each lesson is interactive: `ps16-voltage`, `ps17-inertia`, `ps18-share`, `ps19-sharing` and `ps20-droop`. The five were the last `planned` entries of Power Systems in the map: the course has its twenty lessons, and `microgrid-structure-and-droop-control` is its last (no `next`). The module `ps.sst` keeps its three articles of the AIPE website and has no lesson.

## What changes for the website with the lessons of Electric Machines and Drives

One paragraph per batch of lessons is added here as it is merged.

**Batch 1.** Eight lesson pages are new under `/academy/machines-and-drives/` (four English, four `-zh`), all `draft`, the Chinese editions `machine-translation`: `force-torque-and-back-emf` and `losses-efficiency-and-ratings-of-machines` (module `md.electromechanics`), `transformer-tests-losses-and-regulation` (module `md.transformers`) and `windings-mmf-and-the-rotating-field` (module `md.rotating-fields`). Their sources are in the new folder `curriculum/machines-and-drives/machine-fundamentals/`, and their figures arrive as `assets/academy/machines-and-drives/machine-fundamentals/*.svg` (prefixes `md01-` to `md04-`). One figure of each lesson is interactive, with frames and a manifest as described below: `md01-angle`, `md02-overload`, `md03-load` and `md04-field`. The four were `planned` entries of the map and are now lessons; they are the first lessons of the subject, so the course has a first page (`force-torque-and-back-emf`, which has no "Previous") and ends, for now, at `windings-mmf-and-the-rotating-field`, which has no `next`. Every number of these pages is computed from the course drive (`labs/machines-and-drives/drive_design.py`), whose parameters are assumed: no page should present them as measurements or as data of a product.

**Batch 2.** Ten lesson pages are new under `/academy/machines-and-drives/` (five English, five `-zh`), all `draft`, the Chinese editions `machine-translation`: `dc-machine-model-and-torque-speed-curve` (module `md.dc-machines`), `mechanical-load-and-four-quadrant-operation` and `dc-drive-with-cascaded-control` (module `md.drive-systems`), `induction-machine-slip-and-equivalent-circuit` and `induction-machine-torque-speed-and-starting` (module `md.induction-machines`). Their sources are in the new folders `curriculum/machines-and-drives/dc-and-ac-machines/` and `curriculum/machines-and-drives/drives-and-control/`, and their figures arrive as `assets/academy/machines-and-drives/dc-and-ac-machines/*.svg` (prefixes `md05-`, `md08-`, `md09-`) and `assets/academy/machines-and-drives/drives-and-control/*.svg` (prefixes `md06-`, `md07-`). One figure of each lesson is interactive: `md05-voltage`, `md06-start`, `md07-speed`, `md08-flow` and `md09-rotor-resistance`. The five were `planned` entries of the map and are now lessons. `next` changed on `windings-mmf-and-the-rotating-field` and its `-zh` twin, which now lead to the first of them; the course ends, for now, at `induction-machine-torque-speed-and-starting`. The lesson `induction-machine-slip-and-equivalent-circuit` holds a Markdown table (the lines of an assumed nameplate), the first table in a picture-first lesson.

**Batch 3.** Six lesson pages are new under `/academy/machines-and-drives/` (three English, three `-zh`), all `draft`, the Chinese editions `machine-translation`: `volts-per-hertz-control` (module `md.scalar-control`), `synchronous-machine-field-and-reluctance-torque` (module `md.synchronous-machines`) and `pmsm-construction-flux-and-back-emf` (module `md.pmsm`). Their figures arrive as `assets/academy/machines-and-drives/drives-and-control/*.svg` (prefix `md10-`) and `assets/academy/machines-and-drives/dc-and-ac-machines/*.svg` (prefixes `md11-`, `md12-`). One figure of each lesson is interactive: `md10-frequency`, `md11-load-angle` and `md12-speed`. The three were `planned` entries of the map and are now lessons. `next` changed on `induction-machine-torque-speed-and-starting` and its `-zh` twin, which now lead to the first of them; the course ends, for now, at `pmsm-construction-flux-and-back-emf`.

**Batch 4.** Eight lesson pages are new under `/academy/machines-and-drives/` (four English, four `-zh`), all `draft`, the Chinese editions `machine-translation`: `space-vectors-and-machine-dq-equations` (module `md.machine-dq-models`), `field-oriented-control-of-pmsm`, `mtpa-and-field-weakening` and `field-oriented-control-of-induction-machines` (module `md.foc`). Their figures arrive as `assets/academy/machines-and-drives/drives-and-control/*.svg` (prefixes `md13-` to `md16-`). One figure of each lesson is interactive: `md13-plane`, `md14-coupling`, `md15-speed` and `md16-detuning`. The four were the last `planned` entries of the subject; with them the map holds no planned entry of Electric Machines and Drives and the course has its last page, `field-oriented-control-of-induction-machines`, which has no `next`. `next` changed on `pmsm-construction-flux-and-back-emf` and its `-zh` twin, which now lead to the first of the four.

## What changes for the website with the lessons of Renewable Energy

One paragraph per batch of lessons is added here as it is merged.

**Batch 1.** Six lesson pages are new under `/academy/renewable-energy/` (three English, three `-zh`), all `draft`, the Chinese editions `machine-translation`: `energy-power-and-conversion-efficiency` (module `re.conversion`), with figures in `assets/academy/renewable-energy/energy-conversion/*.svg` (prefix `re01-`), and `pv-modules-strings-and-partial-shading` (module `re.pv`) and `maximum-power-point-tracking` (module `re.mppt`), with figures in `assets/academy/renewable-energy/solar-photovoltaics/*.svg` (prefixes `re02-`, `re03-`). One figure of each lesson is interactive, all of kind `range`: `re01-day` (hour of the day, twelve steps of two hours, default 24 h), `re02-power` (irradiance on the one shaded module, eleven steps from 0 to 1000 W/m², default 500 W/m²) and `re03-step` (size of the tracking step, six values from 1 V to 32 V, default 4 V). The three were `planned` entries of the map and are now lessons, so the map holds 12 planned entries of Renewable Energy. `next` of the reference lesson `solar-pv-fundamentals` now names `pv-modules-strings-and-partial-shading`; nothing else of that record or of its lesson changed. Every number of these lessons is a calculation on the assumed course plant and its synthetic day; no page should present one as a measurement, as the data of a product or as the weather of a place.

**Batch 2.** Ten lesson pages are new (five English, five `-zh`), all `draft`, the Chinese editions `machine-translation`: `solar-resource-and-array-yield` and `pv-inverter-architectures` (module `re.pv-systems`), with figures in `assets/academy/renewable-energy/solar-photovoltaics/*.svg` (prefixes `re04-`, `re05-`); `storage-technologies-and-sizing` (module `re.storage`), `battery-models-and-state-of-charge` and `battery-management-and-charging` (module `re.batteries`), with figures in `assets/academy/renewable-energy/energy-storage/*.svg` (prefixes `re06-`, `re07-`, `re08-`). One figure of each lesson is interactive, all of kind `range`: `re04-cloud`, `re05-ratio`, `re06-duration`, `re07-ocv` and `re08-phases`; their parameters, steps and defaults stand in their manifests. The five were `planned` entries of the map and are now lessons. The map of kinds of storage in `re06-map` shows assumed orders of magnitude, as its subtitle says; no page should present it as a survey or as the data of products.

**Batches 3 and 4, first part.** Eight lesson pages are new (four English, four `-zh`), all `draft`, the Chinese editions `machine-translation`: `wind-turbine-power-and-control-regions` (module `re.wind`), with figures in `assets/academy/renewable-energy/wind-energy/*.svg` (prefix `re09-`); `variability-ramps-and-smoothing` (module `re.integration`), `pv-storage-hybrid-system` (module `re.hybrid-systems`) and `rule-based-and-optimal-dispatch` (module `re.energy-management`), with figures in `assets/academy/renewable-energy/grid-integration-and-systems/*.svg` (prefixes `re12-`, `re13-`, `re14-`). One figure of each lesson is interactive, all of kind `range`: `re09-curve`, `re12-cloud`, `re13-day` and `re14-capacity` (which takes the place of `re14-price`, withdrawn before it was published: the plan now steps the usable capacity of the battery); their parameters, steps and defaults stand in their manifests. The four were `planned` entries of the map and are now lessons. The costs in `rule-based-and-optimal-dispatch` are in the units of a made-up tariff in no currency; no page should print a currency sign beside them.

**Batches 3 and 4, second part.** Four lesson pages are new (two English, two `-zh`), both lessons `draft`, the Chinese editions `machine-translation`: `hosting-capacity-and-voltage-rise` (module `re.integration`) and `renewable-system-design-study` (module `re.system-design`), with figures in `assets/academy/renewable-energy/grid-integration-and-systems/*.svg` (prefixes `re11-`, `re15-`). One figure of each is interactive, of kind `range`: `re11-rise` and `re15-sweep`. The generation beyond the 10 kW of the plant in `hosting-capacity-and-voltage-rise` is hypothetical, and the voltage band is the planning band of the course network; no page should present either as a connection study or as a standard's limit.

**The last lesson.** Two lesson pages are new (one English, one `-zh`), `draft`, the Chinese edition `machine-translation`: `wind-generator-and-converter-concepts` (module `re.wind`), with figures in `assets/academy/renewable-energy/wind-energy/*.svg` (prefix `re10-`) and one interactive figure of kind `range`, `re10-split` (wind speed, nine steps from 4 m/s to 12 m/s, default 8 m/s). With it the fifteen lessons of the course are written and the map holds no planned entry of Renewable Energy.

## What changes for the website with the close of the three courses

No page, address, figure or manifest is new or gone beyond what the three sections above list batch by batch. In all: 102 lesson pages (51 English, 51 `-zh`) under `/academy/power-systems/`, `/academy/machines-and-drives/` and `/academy/renewable-energy/`, every lesson `draft`, every Chinese edition `machine-translation`, and 51 interactive figures, one in each lesson.

- **`generated/curriculum-map.json`.** The map holds no planned entry. The three subjects keep `plan: active`.
- **`generated/knowledge-graph.json`, the learning paths.** The paths `power-systems-intro`, `machines-and-drives-intro` and `renewable-energy-intro` keep their ids. Their stages are now consecutive pieces of the map's order, and `lessons` of a stage lists the lessons of its modules in that order, both editions; before, most of these lists were empty. Stage ids that changed: in `power-systems-intro` the stage `machines` stands before `power-flow`, `stability` holds stability and frequency control only, and a new stage `converters-in-the-grid` follows it; in `machines-and-drives-intro` the stages `machines` and `drives` are replaced by `dc-machines-and-drives`, `induction-machines`, `synchronous-machines` and `vector-control`; in `renewable-energy-intro` the module `re.pv-systems` moved from the stage `integration` to the stage `pv`. A page that shows a path by its stages needs no change; a page that names a stage id does.
- **Interactive manifests.** A step's `number` now has six significant digits at most (see Manifest below). Thirteen numbers in six manifests of Foundations, Power Electronics and Power Systems changed in their last digits with that rule; no frame, text or order of steps changed.

## What changes for the website with the open breaker and the wound-rotor machine

No page, address or manifest is new or gone. Three figures are redrawn with two new symbols of the schematic kit, each in its four editions: `ps01-single-line` (the breaker of the standby generator set is drawn open), `ps20-island` (the breaker at bus 1 is drawn open, and keeps its label) and `re10-concepts` (the doubly-fed generator has its rotor winding as a circle inside the machine, with its own terminal). The records of two lessons and their Chinese editions have a new `sha256`, because the alternative text of the figure in the lesson says what is now drawn: `per-unit-network-and-single-line-diagram` and `wind-generator-and-converter-concepts`.

## Interactive figures

Some figures of a picture-first lesson can be stepped through on the website: one parameter, a few steps, and a complete picture for each step. The rule is **frames, not data**. This repository draws every step as a finished static SVG in the shared figure style, with the axes and the layout held still so that only the content moves. The website draws nothing and computes nothing: its viewer exchanges the picture and shows the texts of the step.

### Files

An interactive figure lies beside the plain figure, which stays what it was: the picture the lesson's Markdown links, the print version, and what a reader sees without script.

| File | What it is |
| --- | --- |
| `<figure>.svg` | the plain figure; it is also the frame of the default step |
| `<figure>.fNN.svg` | the frame of step NN for every other step, NN being the place of the step in the manifest counted from 01; there is no `fNN` file for the default step |
| `<figure>.interactive.json` | the manifest, one for all languages |

Every frame has the twins of a plain figure, and for an interactive figure all of them are required: `<frame>.narrow.svg`, and where the plain figure has a Chinese twin also `<frame>.zh-CN.svg` and `<frame>.zh-CN.narrow.svg`. The language comes before the edition, as in plain figures.

- **Finding the manifest.** A figure is interactive when `<figure>.interactive.json` exists beside the picture the lesson links. A Chinese page links `<figure>.zh-CN.svg`; its manifest is the same `<figure>.interactive.json`.
- **Finding a frame file.** Take the name of the file the page shows for the plain figure (`c1-duty.svg`, `c1-duty.narrow.svg`, `c1-duty.zh-CN.svg` or `c1-duty.zh-CN.narrow.svg`) and replace the leading `<figure>` by the `frame` of the step: `c1-duty.f03.zh-CN.narrow.svg`. Where the page serves the narrow twin through `<picture>`, the viewer exchanges both the `srcset` of the `<source>` and the `src` of the `<img>`.
- **What a lesson links.** Only the plain figure. The build refuses a lesson that links a frame.
- **What the sync copies.** The manifest and every frame it names, in all their twins, next to the plain figure. The served `.interactive.json` stays byte-identical to the file here.

### Manifest

It is validated against [`schemas/interactive-figure.schema.json`](../schemas/interactive-figure.schema.json), a flat schema without references to other files, at a path that will not move. It holds:

- `schema_version`, `"1.0"`. A viewer that meets another value shows the plain figure without controls.
- `figure`: the name of the plain figure without `.svg`.
- `languages`: `["en", "zh-CN"]` where the plain figure has a Chinese twin, `["en"]` otherwise. A Chinese picture-first lesson must use Chinese figures, so a manifest with `["en"]` alone can only belong to a figure that no Chinese lesson uses.
- `parameter`: `id` (a short identifier, unique among the interactive figures of one lesson, from which a page may build the id or the name of its control), `label` (shown beside the control) and `kind`.
  - `range` is an ordered quantity, shown as a slider. Each step carries `number`, the value of the parameter as a number, and the steps stand in ascending order of it. The values need not be evenly spaced, so the slider moves over the step indices, from 0 to the number of steps less one, and shows `value` as text; `number` is for the order, not for display: a page reads the order of the steps from it and what it shows from `value`. It is written with six significant digits at most, rounded where the figure script makes it, so that it is the same on whichever machine builds the figures; the build refuses a longer one.
  - `steps` is a set of named states, shown as buttons in the order given; its steps carry no `number`.
- `default`: the index of the step the plain figure shows, **counted from 0**. Frame files are counted from 01, so `default: 4` is the fifth step and there is no `f05` file.
- `steps`, two to twelve, in order. Each has `frame` (the plain figure for the default step, `<figure>.fNN` otherwise), `value` (the parameter value or the name of the state), `alt` (one or two short sentences, 240 characters at most, that say what this step shows) and zero to three `readouts`, each a `label` and a `value`. All steps have the same read-outs: the same number of them, with the same labels in the same order, so a page can lay them out once.

**Texts.** Every text is an object with one entry per language of `languages`. Every text is finished plain text: a value comes formatted with its unit, and a page formats no number. A page inserts a text as text, never as markup; the schema refuses `<` and `>` in them.

**Alternative text.** Before the reader touches the control, the picture keeps the alternative text of the lesson's Markdown. When the viewer shows a step, it sets the `alt` of that step as the alternative text of the picture. The `<title>` and `<desc>` inside a frame describe the figure as drawn at the default step and are not meant to be read out per step.

### What the schema cannot say

The schema fixes the shape of the manifest. The rest is checked by `scripts/interactive_figures.py`, which `scripts/build_catalogue.py` runs over every manifest and frame under `assets/`, so a file from a revision of this repository whose build passes has passed all of it. A website that validates against the schema alone should know that the schema does not express:

- the file name (`<figure>.interactive.json`) and that the manifest lies beside a figure which a picture-first lesson links;
- `languages` being exactly those of the plain figure, and every text having exactly those languages;
- `default` lying within the steps, the default step naming the plain figure and step NN naming `<figure>.fNN`;
- the ascending order of a range, distinct values, and equal read-outs in all steps;
- that every frame file exists, and what a frame may hold (below);
- that no frame lies in the folder which no manifest names.

### Frames

- **One canvas.** Within a language all wide frames have the same `viewBox`, `width` and `height` on their root element, and all narrow frames have one, so the page does not move when the picture is exchanged. A wide frame is 720 px wide and a narrow one 290 px. The two languages of a figure may differ in height, because a title can wrap differently; a page shows one language.
- **A static drawing.** A frame is parsed and may hold only what a drawing needs: the elements `svg`, `title`, `desc`, `style`, `g`, `line`, `polyline`, `polygon`, `path`, `rect`, `circle`, `text` and `tspan`, with a fixed list of attributes. Script, links, embedded pictures, animation, references to anything outside the file, document types and entities are refused whatever their spelling. A `<title>` and a `<desc>` are required.
- **Readable.** Text is at least 11 px at the width the edition is shown at; a subscript may be 76 % of the text around it. Font sizes are given in px or as that percentage only, and the only transform is a translation.
- **Small.** A frame is at most 60 000 bytes.
- **Different.** Two steps of a figure do not share a picture.

### Limits

One parameter per figure, at most twelve steps, at most three read-outs per step, at most two interactive figures per lesson.

What no check of the build can see is whether the texts of a step describe its picture. That is a rule for the author and a test per lesson: every number a frame or a read-out shows is printed by the lesson's lab, and the lesson's test asserts it frame by frame (`frames_show` in `tests/lesson_checks.py` and `tests/visual_lesson_checks.py`). The checks read what is drawn, not the title or the description of a frame. The figure script writes the frames and the manifest from the same call of the lab and refuses a stale file under `--check`.

### What the website does

One generic viewer for every interactive figure: a slider or a row of buttons with the value and the read-outs as text, operable from the keyboard, no autoplay, and the plain figure when script is off. The sync validates the manifest against the schema and writes it into the page.

Where something is missing, the plain figure stands: a manifest that fails validation or carries an unknown `schema_version` gives a page without controls, and the sync should report it; a frame that fails to load leaves the picture that was shown before.

### The interactive figures of the lessons written before the common harness

Each of these twenty-one lessons has one interactive figure (the lesson on the switching cell, where the form was tried first, has two). They lie in the folders of their modules under `assets/`; the manifest beside each is the authority, this table an overview:

| Figure | Kind | Parameter | Steps | From … to | Default |
| --- | --- | --- | --- | --- | --- |
| `a1-stepping` | `range` | number of steps | 6 | 2 steps … 100 steps | 10 steps |
| `a2-balance` | `range` | share of the period with positive voltage | 5 | 30 % … 70 % | 60 % |
| `a3-spectrum` | `range` | duty cycle of the rectangle | 9 | 10 % … 90 % | 50 % |
| `a4-adding` | `range` | angle by which the current lags | 7 | 8.1° (power factor 0.99) … 60.0° (power factor 0.5) | 25.8° (power factor 0.9) |
| `c1-duty` | `range` | duty cycle of the upper switch | 9 | 10 % … 90 % | 50 % |
| `c1-states` | `steps` | state of the cell | 2 | Upper switch on … Lower switch on | Upper switch on |
| `l1-bridge-state` | `steps` | switching state | 8 | V0 (0, 0, 0) … V7 (1, 1, 1) | V1 (1, 0, 0) |
| `l2-carrier-reference` | `range` | modulation index m | 5 | M = 0.20 … M = 1.00 | M = 0.84 |
| `l3-references` | `steps` | signal added to all three references | 3 | Sine alone … Min-max (space-vector) | One-sixth third harmonic |
| `l4-who-conducts` | `range` | angle by which the current lags the source voltage | 6 | 0° … 85° | 25.8° |
| `l5-step-response` | `range` | crossover frequency over switching frequency | 6 | 1/40 … 1/8 | 1/20 |
| `d1-arrangements` | `steps` | arrangement of devices | 6 | all five … bidirectional switch | all five |
| `d2-r-on-temperature` | `range` | junction temperature | 7 | 25 °C … 175 °C | 150 °C |
| `d3-turn-on` | `range` | external gate resistance | 5 | 5 Ω … 20 Ω | 10 Ω |
| `d4-gate-current` | `range` | external gate resistance | 7 | 5 Ω … 30 Ω | 10 Ω |
| `d5-bootstrap-voltage` | `range` | share of the period the upper switch is on | 7 | 20 % … 98 % | 90 % |
| `d6-dead-time` | `range` | dead time | 6 | 150 ns … 600 ns | 150 ns |
| `t1-frequency` | `range` | switching frequency | 8 | 2 kHz … 40 kHz | 10.05 kHz |
| `t2-efficiency-curve` | `range` | load | 10 | 10 % … 100 % | 100 % |
| `t3-ladder` | `range` | thermal resistance of the heat sink | 7 | 0.6 K/W … 1.8 K/W | 1.2 K/W |
| `t4-overload` | `range` | duration of the overload | 8 | 1 s … 1000 s | 10 s |
| `t5-iteration` | `range` | thermal resistance of the heat sink | 7 | 0.6 K/W … 2.7 K/W | 1.2 K/W |

What changed for the plain figures: each is now the frame of its default step, drawn on a canvas of fixed height and on axes that hold every step, and carries the read-outs of its step as drawn text. Their files and hashes change; their names, their alt texts in the lessons and the numbers they showed do not. `d3-turn-on`, `d4-gate-current`, `d5-bootstrap-voltage`, `a2-balance`, `a3-spectrum` and `l5-step-response` got wider axes for it. The lessons written on the common harness state their interactive figures in their figure modules (`scripts/lesson_figures/`), by the same contract.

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
