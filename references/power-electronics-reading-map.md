# Power Electronics Reading Map

This file records how AIPE Academy relates to established power electronics learning resources.

The main technical inspiration for this track is:

- Robert W. Erickson and Dragan Maksimovic, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020.

Use the book as a rigorous reference. Use this repository as an open, AI-guided learning path.

Publisher record: [third edition, 2020](https://link.springer.com/book/10.1007/978-3-030-43881-4).

For verified CU Boulder course resources, access limitations, and the proposed Education → Research progression, see the [foundation review (中文)](erickson-foundation-review.zh-CN.md) and [source register](erickson-sources.json). Last checked: 2026-09-06.

## How This Project Should Use References

- Do not copy textbook chapters, examples, figures, or problem statements.
- Do create original explanations, simulations, diagrams, prompts, and projects.
- Do cite sources when a topic is clearly inspired by a specific reference.
- Do separate beginner orientation from advanced derivation.
- Do translate advanced ideas into learning paths, not shortcuts that hide important assumptions.

## Book-Inspired Knowledge Areas

The academy track should gradually cover these areas in original form:

- introduction to power conversion
- steady-state converter analysis
- losses, efficiency, and equivalent circuit thinking
- practical switch realization
- discontinuous conduction mode
- converter topologies
- averaged modeling and AC equivalent circuits
- converter transfer functions
- controller design
- magnetics and magnetic component design
- design-oriented analysis
- input filter design
- current-programmed control
- digital control
- rectifiers and harmonics
- resonant conversion and soft switching

## Where Each Area Sits In The Curriculum Map

The table holds the areas above against the [curriculum map](../generated/curriculum-map.md). It is AIPE Academy's own mapping of subject areas to its modules: a check of scope and order, not a companion to the book. No lesson follows a chapter, and no text, example, figure, problem or notation is taken from it. A lesson is `written` in this repository, an `article` on the AIPE website that the map links, or `planned`.

| Knowledge area | Module | Lessons |
| --- | --- | --- |
| Introduction to power conversion | `pe.topologies` | `switching-cells-and-steady-state-balance` (written) |
| Steady-state converter analysis | `pe.topologies`, `pe.buck`, `pe.boost` | `switching-cells-and-steady-state-balance` (written), `buck-converter-fundamentals` (written), `boost-converter-fundamentals` (written), `buck-boost-converter-fundamentals` (written) |
| Losses, efficiency and equivalent circuits | `pe.topologies`, `pe.losses` | `steady-state-equivalent-circuit-and-efficiency` (written), `conduction-and-switching-loss-estimation` (written), `loss-breakdown-and-efficiency-curves` (written) |
| Practical switch realisation | `pe.devices` | `the-ideal-switch-and-real-devices` (written), `power-diodes-and-reverse-recovery` (written) |
| Discontinuous conduction mode | `pe.buck` | `buck-converter-fundamentals` (written), which treats the boundary and the discontinuous mode of the buck converter |
| Converter topologies | `pe.boost`, `pe.isolated` | `buck-boost-converter-from-zero-to-everything` (article), `cuk-sepic-zeta-converters` (article), `flyback-converter-from-zero-to-everything` (article), `forward-converter-from-zero-to-everything` (article), `push-pull-half-bridge-full-bridge` (article) |
| Averaged modelling and AC equivalent circuits | `pe.modelling` | `averaging-and-the-buck-small-signal-model` (planned), `small-signal-modelling-boost-converter` (article) |
| Converter transfer functions | `f.signals`, `pe.modelling` | `transfer-functions-and-bode-plots` (planned), `averaging-and-the-buck-small-signal-model` (planned) |
| Design-oriented analysis | `pe.modelling` | `design-oriented-analysis-of-transfer-functions` (planned) |
| Controller design | `f.signals`, `pe.control` | `feedback-loop-gain-and-stability-margins` (planned), `voltage-mode-control-and-compensator-design` (planned), `cascaded-loops-limits-and-anti-windup` (planned) |
| Input filter design | `pe.control` | `input-filter-design-and-loop-interaction` (planned) |
| Current-programmed control | `pe.control` | `current-mode-control` (planned) |
| Digital control | `pe.control` | `digital-control-sampling-and-delay` (planned), `dq-frame-and-current-loop` (written) |
| Magnetics and magnetic component design | `f.magnetism`, `pe.magnetics`, `pe.isolated` | `magnetic-circuits-and-inductance` (planned), `inductor-design-step-by-step` (written), `core-loss-and-winding-loss` (written), `transformer-design-for-converters` (written) |
| Rectifiers and harmonics | `f.ac`, `pe.rectifiers` | `periodic-waveforms-average-rms-and-harmonics` (written), `diode-rectifiers-single-and-three-phase` (written), `power-factor-correction-boost-rectifier` (written) |
| Resonant conversion and soft switching | `pe.resonant` | `soft-switching-zvs-and-zcs` (written), `llc-gain-curve-fundamentals` (written), `llc-resonant-converter` (article) |

Where AIPE Academy differs on purpose:

- **Order.** Magnetic design comes before modelling and control, because the first converter labs need an inductor that is designed and not assumed. Isolated converters come after control and open with the transformer.
- **Running design.** The written modules carry one 10 kW three-phase inverter from the switch position to the junction temperature. DC-DC converters are the entry to the subject (switching cell, buck, boost) and the first plant for modelling and control.
- **More depth in the hardware.** Reading a device datasheet, switching behaviour and gate driving, loss budgets, thermal networks and electro-thermal iteration, layout and conducted EMI, measurement and protection: what a first prototype asks for.
- **Subjects outside the list.** Three-phase inverters and their modulation are taught in four written lessons; device characterisation and reliability are reading modules made of the AIPE website's articles.

## AIPE Academy Translation

The academy should translate rigorous references into:

- beginner maps
- prerequisite bridges
- small simulations
- design notebooks
- AI tutor prompts
- project briefs
- self-check questions
- open contribution tasks

The north star is simple: help learners move from confusion to capability.
