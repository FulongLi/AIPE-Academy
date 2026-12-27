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

A shared test adds one rule the build does not check
(`tests/test_formula_widths.py`): no formula is wider than a phone's line. A
renderer sets a formula on one line and does not break it, so a wide one makes
a reader scroll sideways inside a sentence. The test estimates the width from
the source and allows 14 em to a display formula and to a formula inside a
sentence, and 12 em to one inside a numbered step, a list item or a table row;
on the website a phone's line is 15 em of a formula, and 13 em inside a step.
Set one formula to a display, not several side by side with `\qquad`; break a
long one at a relation or an operator into two displays, the second beginning
with `{}` and that sign, or with `{} \times` where a product is broken; inside
a sentence or a step, split a long formula into two that stand next to each
other, so that the line can break between them. A formula that cannot be
broken without harm, one large fraction or one root, is named in the test's
list of exceptions with its width and the reason.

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
- Every circuit schematic and every single-line diagram is drawn through
  `scripts/schematic_kit.py`, every block diagram through `scripts/block_kit.py`
  and every phasor diagram through `scripts/phasor_kit.py`, never by hand-placed
  lines, boxes, arrows or symbols. The section "Schematics and block diagrams"
  below says how.
- Each lesson should have one figure that can be stepped through on the
  website, where a quantity is worth exploring: the duty cycle against the
  output voltage, a gate resistance against a switching time, a load against
  an efficiency. A beginner learns more from moving one thing and watching
  the rest than from a second static plot. One parameter, at most twelve
  steps, at most two such figures per lesson; a lesson without a quantity
  worth moving has none. The figure script draws a complete static frame for
  every step on one canvas (`Figure(..., fixed=True)`), with the axes and the
  layout held still, and writes the manifest `<name>.interactive.json` through
  `scripts/interactive_figures.py`; the plain `<name>.svg` is the default step
  and stays the picture the lesson links. Every number of a frame or a
  read-out comes from the lab and is asserted by a test, and the caption says
  in one clause that the figure can be changed on the website. The contract is
  in `docs/website-integration.md`.
- What experience with the first twenty figures adds: the default step is the
  case the lesson teaches, and the plain figure must stay as good a picture of
  it as before (do not flatten it to make room for an extreme step; clip the
  extreme step at the edge of the plot and say so). The lab exports the tuple
  of step values and returns one row per step. A read-out stands in what is
  drawn, on a line short enough not to be broken in the narrow edition; the
  description of a frame does not count. The canvas of a frame depends on how
  its title, legend and notes wrap, so keep those texts of one length from
  step to step, or put what changes on lines of its own. A step outside the
  range in which the lab's model is checked says so in its picture and its
  alt text.
- Where an AIPE tool does the calculation, the lab compares itself with that
  tool installed from its release tag (`requirements-labs.txt`) and reports the
  differences; without the tool or without ngspice it says which part it
  skipped. Claim only what the tool's documentation at that tag says.

### The harness of a lesson

A new lesson adds four things and edits no shared list:

| What | Where | Built on |
| --- | --- | --- |
| the lab | `labs/<domain>/<name>.py` | the contract of `labs/buck_open.py` |
| the figures | `scripts/lesson_figures/<name>.py`, one module per lesson | `scripts/figure_tools.py` |
| the tests | `tests/test_<name>.py`, one class per lesson | `tests/lesson_checks.py` |
| the lesson | two Markdown files and two records in `curriculum/catalogue.json` | `templates/lesson-template-visual.md` |

- **Figures.** `scripts/build_lesson_figures.py` finds every module in `scripts/lesson_figures/` and writes its
  figures in both languages and both editions, with the frames and the manifest of an interactive figure;
  `--check` refuses a stale file, a file no module draws and a placeholder. A module states `OUT` (a folder under
  `assets/` that no older `build_*_figures.py` script writes), `PREFIX` (what its figure names begin with),
  `FIGURES` (name to function) and, where a figure is interactive, `INTERACTIVE`; `scripts/figure_tools.py` says
  exactly what each holds and hands on `Figure`, `Plot`, `Schematic`, `BlockDiagram`, `T`, `both`, `v`, `num`,
  `unit` and `render_all`. There is no build script per module and nothing to add to CI.
- **Placeholders.** While a lesson is drafted, `figure_tools.placeholder(name, kind, title, what, parts)` stands
  for a schematic or block diagram not yet drawn; `--placeholders` lists those left. A placeholder cannot reach
  main: `--check` and the lesson's own test refuse it.
- **Tests.** A test class subclasses `lesson_checks.LessonChecks` beside `unittest.TestCase`, states `SLUG`,
  `FOLDER`, `MODULE`, `FIGURES`, `GIVEN`, `INTERACTIVE` and `quoted()`, and inherits the checks every picture-first
  lesson must pass: numbers from the lab, editions in step, figures current and used, static accessible images,
  the interactive contract, registration. It adds the statements of its own lesson, and `frames_show` for the
  numbers of every frame. `lesson_checks.lab_runs_and_refuses` checks a lab's command line.
  One inherited check reads the Chinese texts of every manifest for an English word left in them (a text put
  together outside the language being written); a lower-case symbol of the lesson that must stand there is named
  in `LATIN_ALLOWED`.
- **Shared code.** What two figure modules share lives in a file of `scripts/lesson_figures/` whose name begins
  with an underscore (`_bars.py`, used as `from _bars import bar_row`): the builder does not take it for a module.
- The lessons written before this harness keep their older scripts (`build_inverter_figures.py` and the others)
  and tests; they are not moved.

### Schematics and block diagrams

The kits (circuits and single-line diagrams, block diagrams, phasor diagrams)
draw into a `Figure` of `scripts/figure_style.py`, in both editions and both
languages, and each refuses a drawing that breaks a rule: the build fails
with a sentence that names the part and the rule. A figure script says what
stands where; it sets no line, no symbol and no label position by hand.

**A circuit** (`scripts/schematic_kit.py`):

```python
sch = Schematic(fig, y=24)                       # a fragment; grid line 0 at canvas height 24, scale and place fitted
q = sch.part("mosfet", (10, 2), label=sym("Q", "1"))
d = sch.part("diode", (10, 8), label=sym("D", "1"))
l = sch.part("inductor", (16, 5), "left", label=sym("L"))
sch.wire(q.pin("s"), d.pin("k"))                 # horizontal or vertical pieces only
sch.wire((10, 5), l.pin("a"))                    # the dot at (10, 5) is drawn by the kit
sch.draw()
```

- Symbols: `mosfet`, `igbt`, `npn`, `thyristor`, `diode`, `schottky`, `zener`,
  `inductor`, `capacitor`, `resistor`, `fuse`, `transformer`,
  `transformer_ideal` (two coupled windings without a core: the ideal
  transformer of an averaged model, a coupled inductor; give the ratio as its
  label), `opamp` and `opamp_plus_above` (terminals `n`, `p`, `out`),
  `source_dc`, `source_ac`, `source_step` (a voltage that steps, for a
  transient), `source_current`, `source_controlled_v`,
  `source_controlled_i` (the diamonds of dependent sources), `source` (the plain
  circle), `ground`, `ground_signal`, `ground_chassis`, `ground_earth`,
  `switch_open`, `switch_closed`. A
  two-terminal symbol is four grid steps long; `orient` (`up`, `right`, `down`,
  `left`) says where its first terminal points, `mirror=True` puts a gate on the
  other side. `sch.terminal` is the open circle of a port that leaves the
  drawing, `sch.box` a block for a circuit not drawn (a driver), `sch.frame` a
  dashed outline, `sch.node` the one node the figure is about, `sch.arrow` a
  flow beside the wires (`thick=False` for a signal between two blocks),
  `sch.label` a name beside a node, `sch.band` a region in the accent colour
  behind the drawing (an isolation barrier).
- A voltage is shown by `sch.measure(start, end, label)`: an arrow in
  secondary ink from the point the voltage is measured against to the point
  it is measured at. With `offset=(dx, dy)` it stands that many steps beside
  the two points, with dotted leaders, so that it crosses nothing. It is a
  dimension, not a wire, so it may run at a slant.
- A mesh current is shown by `sch.mesh(at, label)`: a curved arrow in the
  middle of its mesh with the name in its centre, clockwise unless
  `clockwise=False`. It grows to hold its name and is refused where it would
  touch a wire or a part.
- Lay the circuit out by these rules, which the kit checks where it can: the
  power path along one horizontal line; a shunt or a leg upright, hanging from
  it; parts in series two steps apart, parts on one node four, bodies never
  closer than one step (a ground symbol hangs from its node wherever that
  is); the legs of a bridge at one pitch (`sch.pitch(parts)`); nothing ending
  in the air; a block wide enough for its text.
- Labels are placed by the kit: beside an upright part, above a flat one,
  elsewhere when that place is taken, never on a body, a wire, a dot or
  another label. Give `label` (and `value` for a second line) and, if needed,
  the preferred `side`; when the build says there is no free place, give the
  drawing more room, do not shrink the text.
- What has no symbol of its own is composed: a series resistance of a
  capacitor is a `resistor` in series; a parasitic element is its part and
  its wires with `cls="sec dash"`; a common-mode choke is a `transformer`
  laid flat with one winding in each line; a contactor contact is
  `switch_open`; a three-phase source is three `source_ac`; a bridge is built
  from `sch.leg(x, top, upper, lower, gap)`, which returns the two parts and
  the midpoint (`cls=(upper, lower)` gives each switch its own class, such as
  the conducting one), with `sch.pitch` over the legs; a measuring network or a
  two-port is `sch.box`.
- Colour carries meaning only: `cls="s1 thick"` for the conducting path,
  a phase colour for a phase, `accent=True` for the one part the figure is
  about. Everything else stays ink.
- Leave `g` and `x` out: the kit makes the drawing as large as the canvas of
  the edition allows and centres it. Only the frames of an interactive figure
  give `g`, so that every frame has the same scale.
- A symbol the kit lacks is added to it, not drawn in a figure script: from
  the CC0 sheet with `scripts/tools/extract_schematic_symbols.py`, or as an own
  symbol in the kit, with an entry in `THIRD_PARTY_NOTICES.md` where it comes
  from elsewhere. Ask the repository's steward.

**A single-line diagram, a machine, a source of energy** (the same kit). The
symbols are placed with `sch.part` like the others; a one-terminal symbol
has its reference point at its terminal `t` and hangs from it (`orient` says
where the terminal points, so a grid above its busbar is `"down"`).

| Name | What it is | Terminals |
| --- | --- | --- |
| `machine` | a rotating machine on one line: a circle with its letters | `t` |
| `machine_circuit`, `machine_dc` | the same circle in a circuit; `machine_dc` with the two brushes | `a`, `b` |
| `machine_wound` | a machine whose rotor winding is brought out, such as a doubly-fed generator: a circle inside the circle | `a`, `b` the stator, `r` the rotor winding, at the side |
| `transformer_2w` | a two-winding transformer: two circles | `p`, `s` |
| `transformer_3w` | a three-winding transformer: three circles | `p`, and `s`, `t` two steps apart |
| `breaker` | a circuit breaker: a small square on the line | `a`, `b` |
| `breaker_open` | the same breaker open: the line stops short of the square on the side of `b`, the contact swung aside | `a`, `b` |
| `disconnector` | an isolator: a blade and a bar | `a`, `b` |
| `impedance` | a series impedance, such as a cable: a slim rectangle | `a`, `b` |
| `ct` | a current transformer: a ring round the line, with a tap | `a`, `b` on the line, `s` the tap |
| `converter` | a power converter: a square with a diagonal | `a`, `b` |
| `load` | a load: an arrow that leaves the line | `t` |
| `grid` | the external grid, a stiff source: a hatched square | `t` |
| `pv_cell`, `pv_module` | a photovoltaic cell; a module of several cells | `p`, `n` |
| `battery_cell`, `battery` | one cell; several cells, with a dashed middle | `p` (the long plate), `n` |
| `wind_turbine` | three blades on a tower; always `orient="down"` | `t`, at the foot |

- `inside=` says what stands inside a symbol. A machine: one to three
  letters and, if wanted, the supply on a second line, `inside="G"` or
  `inside=("IM", "3~")`. A converter: the supply at its first and at its
  second terminal, each one of `"="`, `"~"`, `"3~"`, as in
  `inside=("=", "3~")`. A transformer: the connection of each winding,
  `"star"`, `"star_earthed"`, `"delta"` or `None`, as in
  `inside=("delta", "star_earthed")`; the marks stand upright however the
  symbol lies. Letters and marks are text of the figure's size, not part of
  the outline, so the symbol (three and a half steps across) must be large
  enough for them. In the wide edition it always is. In the narrow edition a
  second line in a machine and `3~` in a converter need 12.5 canvas units a
  step, which a drawing of at most 34 steps across, labels included, gets;
  one or two letters alone and the marks `=` and `~` need 9; three letters
  need as much as a second line, and three letters above a second line need
  15, the most a drawing gets. A drawing too wide for its letters is refused;
  make it taller instead of wider.
- `bar = sch.bus(at, length, "h" | "v", label=, value=)` is a busbar, a thick
  bar. A wire or a terminal that ends on it, at any grid point
  (`bar.point(k)` is the point `k` steps along), is connected to it, and no
  dot is drawn there. A wire that meets a bar ends there: one that crosses a
  bar or lies on it is refused, because on a bar a crossing cannot be told
  from a connection; a bar passes through no body. Two parts on opposite
  sides of a bar still keep one step apart.
- `sch.shaft(machine, to, label=)` is the shaft of a machine: a double line
  from its circle to a point on the edge of what it turns (a `sch.box`,
  another machine), level with the centre of the circle. It connects
  nothing electrically.
- A relay, a controller or a meter is `sch.box`; a wire from the tap of a
  `ct` ends on its edge. A two-terminal source on one line (`pv_module`,
  `battery`) is joined by one terminal and names the other in `open_pins`.
  The light falls on a photovoltaic symbol from the side of its two arrows;
  `mirror=True` puts them on the other side. Lead a wire one step straight
  into a brush of `machine_dc`.

**A phasor diagram** (`scripts/phasor_kit.py`):

```python
pd = PhasorDiagram(fig, 20, 8, 400, 170)         # the box the diagram is fitted to
v = pd.phasor(230, sym("V"), "voltage", cls="s1")
i = pd.phasor(cmath.rect(10, -0.6435), sym("I"), "current", cls="s2")
drop = pd.phasor(1j * 4.0 * i.value, "j" + sym("X") + sym("I"), "voltage", cls="s4", on=v)
e = pd.phasor(v.value + drop.value, sym("E"), "voltage", cls="s3")
pd.axis()                                        # the reference axis
pd.angle(v, e, "δ")
pd.angle(v, i, "φ")
pd.draw()
```

- A phasor is a complex number; the real part points right, the imaginary
  part up. `on=` puts it on the tip of another phasor of the same scale, so
  that a sum is drawn as a chain that its result closes.
- The third argument names the scale. Phasors of one scale share one length
  per unit; a second scale (the currents) is set so that its longest arrow is
  `share` (0.6) times the longest of the first. The kit chooses the scales
  and the origin; the frames of an interactive figure give `scales=` and
  `origin=` (read them from a diagram drawn once: `pd.scales`, `pd.origin`).
- `pd.angle(first, second, label)` marks the angle between two phasors that
  start at one point, the short way round. Names are placed by the kit:
  beyond the tip, or beside the middle of a phasor that stands on a tip
  (`place="tip"` or `"middle"` changes where it looks first), never on an
  arrow, an arc, the axis or another name and never outside the box. A name
  that finds no place is refused with what is in its way; give the box more
  height in the narrow edition, where a name is larger against the arrows.

**A block diagram** (`scripts/block_kit.py`):

```python
bd = BlockDiagram(fig, y=60)
bd.signal(sym("i", "d", "*"))                    # the arrow that enters
e = bd.sum(below=MINUS)
bd.block("PI", sym("K", "p", ", ") + sym("K", "i"))
bd.block(glyph="saturation", sub=T("limit", "限幅"))
bd.block("1/(R + sL)", T("plant", "被控对象"), accent=True)
bd.signal(sym("i", "d"))                         # the arrow that leaves
bd.feedback(to=e, via=[(T("sensor", "传感器"), "H(s)")], label=T("measured", "测量值"))
bd.draw()
```

- The forward path is one line, left to right, in the order the elements are
  named; the feedback returns below it into a summing junction (`level=2` for
  an outer loop, `take=` for a signal taken before the output); `bd.inject`
  brings a feed-forward term, a disturbance or a test signal in from above.
  A short return round one or two blocks, such as an anti-windup path, is
  `bd.feedback(to=..., take=..., level=0)`: it runs above the line and enters
  from above. `bd.group(first, last, label)` puts a dashed outline with a name
  round neighbouring elements ("digital controller"); `ring=True` draws a ring
  of blocks that nothing enters or leaves.
- Loops may be nested: an inner loop inside an outer loop, each with blocks
  in its return (`via=`), as in speed control round current control. Every
  return has a lane of its own, as far from the next as its blocks and its
  name need: one under the other where the path runs left to right, side by
  side at the left of the path where it runs top to bottom. Of two returns
  on one side of the line the one that reaches round the other has the
  higher level, and two returns share no summing junction. Two returns that
  would cross, two whose lanes do not fit beside the path on a phone, and a
  name of one return that would lie on the other are refused; the error
  names both returns and says what to change (shorten a text, drop a block
  from a return, split the diagram).
- A signal injected under a local return, such as a feed-forward inside a
  loop, stands between the line and that return, which stands off by the
  height of the signal's name. It enters no junction that a return enters
  from the same side: give it a junction of its own.
- What a return, an injected signal or a group adds to the path is checked
  against what stands there: a block of a return lies on no line and no
  other block, a name on no line, no block, no outline of a group and no
  other name, and nothing reaches above the drawing area into the title. A
  diagram that would break this is refused with the two things that would
  meet, or with the `y` it needs.
- Blocks have one height, and one width where the line has room. A block holds
  a title and at most one line under it, or a glyph (`saturation`, `pwm`,
  `sampler`, `hold`, `delay`, `comparator`, `droop`, `rate` for a rate
  limit, `curve` for a characteristic with a maximum, `integrator`,
  `deadband`) and one line; the glyph stands above its line, clear of it.
  Keep titles short: a transfer function or two words.
- Two channels, such as the d and the q axis of a current controller:
  `q = d.channel()` is a second forward path under the first, in the same
  columns, so both name the same kinds of element in the same order. The
  upper channel returns above its line (`d.feedback(to=..., take=...,
  level=0)`), the lower below it; `q.share(block)` passes a block of the
  other channel, which is drawn once across both lines; `d.link(take, to,
  label)` leads the signal after `take` to a summing junction of the other
  channel, which has a sign on the side that faces this one. Each link has
  a lane of its own between the channels, two links that couple the channels
  crosswise cross once without a dot, and a link that would cross a shared
  block is refused. A feed-forward term or a disturbance enters each channel
  from its free side: `d.inject(junction, label)` from above in the upper
  channel, `q.inject(junction, label)` from below in the lower one, into a
  junction that has a sign on that side. `d.draw()` draws both. Two channels
  do not run top to bottom: keep the path short enough for one line on a
  phone, and give the upper channel room above its line (`y`) for its return.
- In the narrow edition a path too long for a phone is drawn top to bottom by
  the kit; nothing has to be done for it, but look at both editions.
- Signal names stand above their arrows; signs stand outside the junction.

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

The map is the only place where the reading order is decided: the
picture-first lessons of a course in the order of the map, the same step for
step in English and in Chinese. Foundations and Power Electronics are one
course, read one after the other; Power Systems, Electric Machines and Drives
and Renewable Energy are a course each. Two places repeat it
and are held to it by `tests/test_reading_order.py`: `next` in the catalogue
record, and the last line of a picture-first lesson, `Previous: […](…). Next:
[…](…).` (`上一课：[…](…)。下一课：[…](…)。`), which names the two
neighbours in that order and nothing else under those two labels. A lesson it
builds on, an older step of the map, or an article on the website is named in
the same line in other words (`This lesson builds on …`, `On the AIPE
website: …`). Placing a lesson between two others therefore changes three
lessons in each language: the new one and its two neighbours. The steps
written before the picture-first form are side entrances: no lesson has one
as its Previous or Next, and each leads into the order by its `next`.

The three courses that are being written have a plan each in
`docs/course-plans/`: the lessons with their objectives, prerequisites, worked
example and interactive figure, the running design every lesson of the
course computes with, and how three writers work side by side.
`tests/test_course_plans.py` holds plan, map and catalogue together, and
`tests/test_running_designs.py` the three designs.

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
| `prerequisites` | slugs of the lessons this one builds on, cross-domain allowed, acyclic; what builds on a lesson is said here, by the lessons that need it |
| `next` | reading order, one meaning only: for a picture-first lesson, the one picture-first lesson that follows it in the map in its course and its own language; empty on the last lesson of a course, and on the last written lesson of a course that is being written. The older steps (`first-circuit-zh`, `buck-converter-fundamentals`, `buck-open-lab`, `buck-converter`, `three-phase-fundamentals`, `solar-pv-fundamentals`) are side entrances: each names the step the map puts after it and so leads into the order. Stage outlines keep the order of the seven-stage path |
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
