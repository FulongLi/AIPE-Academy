# Roadmap: lessons that are not planned for now

The curriculum map (`curriculum/map.json`) lists as `planned` what a course that is being written is meant to contain;
at present every lesson it planned is written, and it holds no planned entry.
The lessons below were planned entries of the map, or lessons thought of for a subject while it was deferred, and are
not in the map now. They are kept here so that the thinking is not lost. None of them is promised.

Power Systems, Electric Machines and Drives and Renewable Energy were deferred until December 2026, with their lessons
listed here. They were then planned in the map, lesson by lesson, and are written: 20, 16 and 15 lessons.
`docs/course-plans/` holds the plan of each. The lessons of the earlier lists that the plans did not take up are in
the second table.

## Removed because another lesson covers them

| Lesson | Module | Why |
| --- | --- | --- |
| Inductors and transformers as components (`inductors-and-transformers-as-components`) | `pe.passives` | the inductor is taught in `magnetic-circuits-and-inductance` and `inductor-design-step-by-step`; the transformer model opens `transformer-design-for-converters` |
| Buck converter in discontinuous conduction (`buck-discontinuous-conduction`) | `pe.buck` | the steady state is in `buck-converter-fundamentals` (conduction boundary, discontinuous conduction, example 2); how the dynamics change belongs to the modelling lessons |
| Boost converter switching lab (`boost-converter-lab`) | `pe.boost` | a lab without a lesson; replaced by the planned `boost-converter-fundamentals`, which carries its own lab |
| Dead time and output-voltage distortion (`dead-time-and-output-distortion`) | `pe.inverters` | covered by the section "What dead time costs" of `dead-time-miller-turn-on-and-protection`; compensation can become a paragraph there |
| Dual-active-bridge analysis lab (`dab-analysis-lab`) | `pe.isolated` | a lab without a lesson; the two articles on the dual active bridge stay in the map |
| Measuring voltage, current and power (`measuring-voltage-current-and-power`) | `f.magnetism` | replaced by `probing-switching-waveforms` and `measuring-efficiency-and-loss`, which sit where a converter exists to be measured |
| Averaged versus switched models (`averaged-versus-switched-models`) | `pe.simulation` | `averaging-and-the-buck-small-signal-model` checks its averaged model against a switched simulation, after `switching-simulation-with-ngspice` |
| The ideal and the real transformer (`ideal-and-real-transformer`) | `md.transformers` | the transformer as a circuit is taught in `transformer-design-for-converters`; `transformer-tests-losses-and-regulation` builds on it with the tests, the losses and the regulation of a power transformer |
| DC machine simulation lab (`dc-machine-lab`) | `md.dc-machines` | a lab without a lesson; `dc-machine-model-and-torque-speed-curve` and `dc-drive-with-cascaded-control` carry their own labs |
| Synchronous machine: phasor diagram and power angle (`synchronous-machine-phasor-diagram-and-power-angle`) | `md.synchronous-machines` | the phasor diagram and the power angle are taught once, in `synchronous-generator-in-the-network`; `synchronous-machine-field-and-reluctance-torque` says where the EMF and the reactance come from and adds the reluctance torque |
| PMSM operating limits and field weakening (`pmsm-operating-limits-and-field-weakening`) | `md.pmsm` | the limits are drawn in the plane of the two currents, which needs the dq model; they are taught in `mtpa-and-field-weakening`, after field-oriented control |
| The per-unit system (`per-unit-system`) | `ps.per-unit` | the reference lesson `three-phase-fundamentals` already teaches the bases, the change of base and why the ideal transformer vanishes; `per-unit-network-and-single-line-diagram` applies them to a whole network |
| Loads and generators as network elements (`loads-and-generators-as-network-elements`) | `ps.components` | the three kinds of bus are taught where they are used, in `power-flow-problem-and-bus-admittance`; the generator has `synchronous-generator-in-the-network` |

## Not taken up when the three subjects were planned

| Lesson | Module | Why |
| --- | --- | --- |
| DC power flow and sensitivities (`dc-power-flow-and-sensitivities`) | `ps.power-flow` | a method for transmission networks; it fails where cables have more resistance than reactance, as in the course network, so the course would teach it on a network it does not have |
| Voltage stability and small-signal stability (`voltage-and-small-signal-stability`) | `ps.stability` | split: voltage stability is `voltage-stability-and-the-pv-curve`; the small-signal stability of machines (eigenvalues of a linearised system) is not taken up, and the interaction of converters with the grid is in `low-inertia-systems` |
| MTPA, field weakening and position estimation (`mtpa-field-weakening-and-sensorless-estimation`) | `md.foc` | maximum torque per ampere and field weakening are `mtpa-and-field-weakening`; estimating the rotor position without a sensor is not taken up |
