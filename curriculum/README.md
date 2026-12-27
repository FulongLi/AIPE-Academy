# Curriculum

AIPE Academy organises knowledge in five domains, each a tree of tracks and
modules ([taxonomy.json](taxonomy.json)), and attaches lessons, labs,
tutorials, guides and stage outlines to modules through
[catalogue.json](catalogue.json). Learning paths are a separate dimension: a
recommended order through the modules, with readiness gates.

The [curriculum map](../generated/curriculum-map.md) (source: [map.json](map.json))
gives the teaching order of the modules of every subject and of the lessons
inside each module. It also places the technical articles of the AIPE website
as external lessons and lists the lessons that are planned but not written.

For a guided first session, use [Start here](../START-HERE.md); AI tutors
follow the [shared skill](../skills/aipe-academy/SKILL.md) and the
[tutor workflow](../prompts/tutor-guide.md).

## Five domains

| Domain | Folder(s) | Complete reference lesson |
| --- | --- | --- |
| Foundations | `00-orientation/`, `01-foundations/` (v0.1), `foundations/` (v0.2) | [DC circuit fundamentals](foundations/circuits/dc-circuit-fundamentals.md), rewritten as a picture-first lesson in English and Chinese (draft); Chinese first lesson and prerequisite path in `01-foundations/`. The eighteen picture-first Foundations lessons are listed in teaching order in the [curriculum map](../generated/curriculum-map.md) |
| Power Electronics | `02-components/` … `06-systems-and-applications/` (v0.1 stages), `power-electronics/` (v0.2) | [Buck converter fundamentals](power-electronics/dc-dc-conversion/buck-converter-fundamentals.md), then the [open Buck lab](03-converters/buck-open-lab.md) and the [Buck design tutorial](03-converters/buck-converter.md) |
| Foundations, picture-first lessons | `foundations/mathematics/`, `foundations/circuits/` | Four lessons in English and Chinese (draft), in this order: [rates, areas and first-order equations](foundations/mathematics/rates-areas-and-first-order-equations.md), [capacitors, inductors and RC/RL transients](foundations/circuits/capacitors-inductors-and-rc-rl-transients.md), [periodic waveforms: average, RMS and harmonics](foundations/circuits/periodic-waveforms-average-rms-and-harmonics.md), [phasors, impedance and AC power](foundations/circuits/phasors-impedance-and-ac-power.md) |
| Power Electronics, first lesson of the course | `power-electronics/dc-dc-conversion/` | [The switching cell: buck, boost and the half-bridge](power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.md) in English and Chinese (draft, picture-first); two of its figures can be stepped through on the website |
| Power Electronics, DC-DC conversion in steady state | `power-electronics/dc-dc-conversion/`, `power-electronics/devices-and-components/` | Three picture-first lessons in English and Chinese (draft): [the steady-state equivalent circuit](power-electronics/dc-dc-conversion/steady-state-equivalent-circuit-and-efficiency.md), [capacitors in power converters](power-electronics/devices-and-components/capacitors-in-power-converters.md) and [the boost converter](power-electronics/dc-dc-conversion/boost-converter-fundamentals.md); four of their figures can be stepped through on the website |
| Power Electronics, picture-first module | `power-electronics/ac-dc-and-dc-ac/` | Three-phase inverter and modulation, four lessons in English and Chinese (draft), starting with [the two-level bridge](power-electronics/ac-dc-and-dc-ac/two-level-inverter-switching-states.md); the lesson on [the dq frame and the current loop](power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) in the same folder belongs to Feedback and digital control |
| Power Electronics, picture-first modules | `power-electronics/devices-and-components/`, `power-electronics/practical-design/` | Power semiconductor devices and Gate driving and protection, three lessons each in English and Chinese (draft), starting with [the ideal switch](power-electronics/devices-and-components/the-ideal-switch-and-real-devices.md) |
| Power Electronics, inside the devices | `power-electronics/devices-and-components/` | Three further lessons of Power semiconductor devices in English and Chinese (draft, picture-first): [power diodes and reverse recovery](power-electronics/devices-and-components/power-diodes-and-reverse-recovery.md), [inside a power MOSFET and an IGBT](power-electronics/devices-and-components/mosfet-and-igbt-structure.md) and [safe operating area](power-electronics/devices-and-components/safe-operating-area.md); one figure of each can be stepped through on the website |
| Power Electronics, magnetics | `power-electronics/magnetics-design/`, `power-electronics/isolated-and-resonant/` | Three picture-first lessons in English and Chinese (draft): [inductor design step by step](power-electronics/magnetics-design/inductor-design-step-by-step.md), [core loss and winding loss](power-electronics/magnetics-design/core-loss-and-winding-loss.md) and [the transformer in a converter](power-electronics/isolated-and-resonant/transformer-design-for-converters.md) |
| Power Electronics, rectifiers and further inverters | `power-electronics/ac-dc-and-dc-ac/` | Five picture-first lessons in English and Chinese (draft): [diode rectifiers](power-electronics/ac-dc-and-dc-ac/diode-rectifiers-single-and-three-phase.md), [power factor correction](power-electronics/ac-dc-and-dc-ac/power-factor-correction-boost-rectifier.md), [the single-phase inverter](power-electronics/ac-dc-and-dc-ac/single-phase-inverter-and-pwm.md), [output filters](power-electronics/ac-dc-and-dc-ac/output-filters-l-lc-lcl.md) and [multilevel inverters](power-electronics/ac-dc-and-dc-ac/multilevel-inverters.md) |
| Power Electronics, buck-boost converter | `power-electronics/dc-dc-conversion/` | One picture-first lesson in English and Chinese (draft): [buck-boost converter fundamentals](power-electronics/dc-dc-conversion/buck-boost-converter-fundamentals.md) |
| Power Electronics, flyback, dual active bridge, soft switching and LLC | `power-electronics/isolated-and-resonant/` | Four picture-first lessons in English and Chinese (draft): [flyback converter fundamentals](power-electronics/isolated-and-resonant/flyback-converter-fundamentals.md), [dual active bridge fundamentals](power-electronics/isolated-and-resonant/dual-active-bridge-fundamentals.md), [soft switching, ZVS and ZCS](power-electronics/isolated-and-resonant/soft-switching-zvs-and-zcs.md) and [the LLC gain curve](power-electronics/isolated-and-resonant/llc-gain-curve-fundamentals.md) |
| Power Electronics, picture-first modules | `power-electronics/losses-and-thermal/` | Switching losses and efficiency (two lessons) and Thermal management (three lessons) in English and Chinese (draft), starting with [estimating conduction and switching loss](power-electronics/losses-and-thermal/conduction-and-switching-loss-estimation.md) |
| Power Systems | `power-systems/` | [Three-phase system fundamentals](power-systems/ac-power-networks/three-phase-fundamentals.md) (reference lesson), then twenty picture-first lessons in English and Chinese (draft), from [the network in per unit](power-systems/ac-power-networks/per-unit-network-and-single-line-diagram.md) to microgrids; their plan is in [docs/course-plans/](../docs/course-plans/power-systems.md) |
| Electric Machines and Drives | `machines-and-drives/` | Sixteen picture-first lessons in English and Chinese (draft), from [force, torque and back-EMF](machines-and-drives/machine-fundamentals/force-torque-and-back-emf.md) to field-oriented control; no reference lesson; their plan is in [docs/course-plans/](../docs/course-plans/machines-and-drives.md) |
| Renewable Energy | `renewable-energy/` | [Solar PV fundamentals](renewable-energy/solar-photovoltaics/solar-pv-fundamentals.md) (reference lesson), then fifteen picture-first lessons in English and Chinese (draft), from [energy, power and conversion efficiency](renewable-energy/energy-conversion/energy-power-and-conversion-efficiency.md) to a design study; their plan is in [docs/course-plans/](../docs/course-plans/renewable-energy.md) |

Lesson URLs on the website are `/academy/<domain>/<slug>/` and never depend on
these folders, so v0.1 files stay where they are. New lessons go into
`<domain>/<track>/` and follow [templates/lesson-template.md](../templates/lesson-template.md)
or the picture-first [templates/lesson-template-visual.md](../templates/lesson-template-visual.md)
(see [docs/curriculum-guide.md](../docs/curriculum-guide.md)).

## The power-electronics learning path (seven stages, preserved)

This track was the first domain inside AIPE Academy and remains its most
developed learning path (`power-electronics-core` in taxonomy.json). There is
one teaching order, that of the [curriculum map](../generated/curriculum-map.md):
the stages below group its modules in that order. The folders of v0.1 keep
their names and their outlines, which were written for the earlier grouping;
where a folder and the map differ, the map decides. Lessons that were thought of but are
not planned for now are kept in [docs/roadmap.md](../docs/roadmap.md). The courses in Power
Systems, Electric Machines and Drives and Renewable Energy were planned lesson by lesson and are written;
their plans, in [docs/course-plans/](../docs/course-plans/README.md), now record what each lesson teaches
and the running design it computes with.

1. [Orientation](00-orientation/README.md): understand what power electronics is and why it matters.
2. [Foundations](01-foundations/README.md): build the electrical, mathematical and measurement intuition needed for the field (F00–F09), introduced as tasks require them.
3. [Switching cell and components](02-components/README.md): the cell every converter is built from, and the real parts that make it possible.
4. [Converters and what it takes to build them](03-converters/README.md): buck and boost in steady state, then gate driving, layout, magnetics, the three-phase inverter, losses and heat (readiness check G1).
5. [Modeling and Control](04-modeling-and-control/README.md): learn how converters behave dynamically and how to regulate them (G2).
6. [Practical Design](05-practical-design/README.md): bring-up, measurement, protection and safety, with a first converter in hand.
7. [Systems and Applications](06-systems-and-applications/README.md): isolated and resonant converters, and how converters become products and infrastructure (G3).

A later Research phase will build on demonstrated design skills through
literature study, reproduction and original investigation; it remains a
planned progression. The curriculum is inspired by the learning philosophy
behind Robert W. Erickson and Dragan Maksimović's *Fundamentals of Power
Electronics* and benchmarked against MIT 6.622 (see
[references/](../references/mit-ocw-baseline.md)); it copies neither.

## Learning loop

Every topic follows the same learner-centred loop:

1. Start with a plain-language explanation and a prediction question.
2. Build a mental model, then do the minimum mathematics.
3. Run a reproducible calculation or simulation and compare it with the prediction.
4. Interpret waveforms, numbers and trade-offs; change one parameter at a time.
5. Ask the AI tutor to challenge your understanding with a fresh task.
6. Record what changed in your thinking (locally, in `learning/`).
7. Move to the next module along your path.

## Status vocabulary

`available` lessons are complete; `draft` lessons are complete enough to study
with care; `outline` records describe planned coverage; modules without any
lesson are `planned`. The generated catalogue
([generated/lessons.json](../generated/lessons.json),
[generated/knowledge-graph.json](../generated/knowledge-graph.json)) is the
authoritative list.
