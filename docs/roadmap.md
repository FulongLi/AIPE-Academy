# Roadmap: lessons that are not planned for now

The curriculum map (`curriculum/map.json`) lists as `planned` only what the power-electronics course is meant to
contain, what it needs from Foundations, and the grid-connected converters that close it. The lessons below were
planned entries of the map until December 2026. They are kept here so that the thinking is not lost. The lessons of
the first table are not coming back under these names, because another lesson does their work. The deferred lessons
are not promised either; their modules stay in `curriculum/taxonomy.json`, and when a subject is taken up, its lessons
return to the map from here.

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

## Power Systems: deferred

| Lesson | Module | Learning objective |
| --- | --- | --- |
| The per-unit system (`per-unit-system`) | `ps.per-unit` | Convert a network with several voltage levels to per-unit on a common base and back. |
| Transmission lines and cables (`lines-and-cables`) | `ps.components` | Compute series impedance and shunt admittance of a line and choose the short, medium or long line model. |
| Loads and generators as network elements (`loads-and-generators-as-network-elements`) | `ps.components` | Represent loads and generators as PQ, PV and slack buses. |
| Three-phase transformer connections and vector groups (`three-phase-transformer-connections`) | `ps.transformers` | Predict phase shift and zero-sequence behaviour from a transformer's vector group. |
| The synchronous generator in the network (`synchronous-generator-in-the-network`) | `ps.machines` | Use the round-rotor model to find the power angle, excitation and reactive capability of a generator. |
| The power-flow problem and the bus admittance matrix (`power-flow-problem-and-bus-admittance`) | `ps.power-flow` | Build Ybus for a small network and write the power-flow equations. |
| Newton-Raphson power flow (`newton-raphson-power-flow`) | `ps.power-flow` | Solve a three-bus power flow in Python and interpret voltages, flows and losses. |
| DC power flow and sensitivities (`dc-power-flow-and-sensitivities`) | `ps.power-flow` | Approximate active power flows linearly and state when the approximation fails. |
| Symmetrical faults and short-circuit level (`symmetrical-fault-currents`) | `ps.faults` | Compute three-phase fault current and short-circuit ratio at a bus from a Thevenin equivalent. |
| Symmetrical components (`symmetrical-components`) | `ps.faults` | Decompose an unbalanced set into positive, negative and zero sequence and build the sequence networks. |
| Unbalanced faults (`unbalanced-faults`) | `ps.faults` | Compute line-to-ground, line-to-line and double-line-to-ground fault currents from connected sequence networks. |
| Overcurrent protection and coordination (`overcurrent-protection-and-coordination`) | `ps.protection` | Grade inverse-time overcurrent relays on a radial feeder. |
| The swing equation and the equal-area criterion (`swing-equation-and-equal-area-criterion`) | `ps.stability` | Find the critical clearing angle of a single machine against an infinite bus. |
| Voltage stability and small-signal stability (`voltage-and-small-signal-stability`) | `ps.stability` | Read a PV curve and the eigenvalues of a linearised system. |
| Frequency control and droop (`frequency-control-and-droop`) | `ps.grid-control` | Explain primary, secondary and tertiary frequency control and compute load sharing from droop settings. |
| Low-inertia power systems (`low-inertia-systems`) | `ps.converter-dominated` | Explain how replacing synchronous machines with converters changes frequency dynamics and fault currents. |
| HVDC and DC distribution (`hvdc-and-dc-distribution`) | `ps.dc-grids` | Compare LCC and VSC HVDC and explain voltage control in a DC network. |
| Microgrid structure and droop control (`microgrid-structure-and-droop-control`) | `ps.microgrids` | Describe AC, DC and hybrid microgrids and share load between converters by droop. |

## Electric Machines and Drives: deferred

| Lesson | Module | Learning objective |
| --- | --- | --- |
| Force, torque and back-EMF (`force-torque-and-back-emf`) | `md.electromechanics` | Derive torque and induced voltage of a simple machine from flux linkage and show that electrical and mechanical power balance. |
| Losses, efficiency and ratings of machines (`losses-efficiency-and-ratings-of-machines`) | `md.electromechanics` | Separate copper, iron and mechanical losses and read a machine nameplate. |
| The ideal and the real transformer (`ideal-and-real-transformer`) | `md.transformers` | Build the transformer equivalent circuit with magnetising and leakage inductance and refer quantities between windings. |
| Transformer tests, losses and regulation (`transformer-tests-losses-and-regulation`) | `md.transformers` | Obtain equivalent-circuit parameters from open- and short-circuit tests and compute efficiency and voltage regulation. |
| Windings, MMF and the rotating field (`windings-mmf-and-the-rotating-field`) | `md.rotating-fields` | Show that three windings 120 degrees apart carrying balanced currents produce a field rotating at synchronous speed. |
| DC machine: model and torque-speed curve (`dc-machine-model-and-torque-speed-curve`) | `md.dc-machines` | Use the armature circuit and the machine constant to predict speed, torque and current at a load. |
| DC machine simulation lab (`dc-machine-lab`) | `md.dc-machines` | Simulate start-up and load steps of a separately excited DC machine in Python. |
| Mechanical load, inertia and four-quadrant operation (`mechanical-load-and-four-quadrant-operation`) | `md.drive-systems` | Write the equation of motion of a drive and identify motoring and braking quadrants. |
| The DC drive with cascaded current and speed control (`dc-drive-with-cascaded-control`) | `md.drive-systems` | Design the inner current loop and the outer speed loop of a chopper-fed DC drive. |
| Induction machine: slip and the equivalent circuit (`induction-machine-slip-and-equivalent-circuit`) | `md.induction-machines` | Explain slip and compute current, torque and efficiency from the per-phase equivalent circuit. |
| Torque-speed curve, starting and parameter tests (`induction-machine-torque-speed-and-starting`) | `md.induction-machines` | Sketch the torque-speed curve from machine parameters and obtain them from no-load and locked-rotor tests. |
| Volts-per-hertz control (`volts-per-hertz-control`) | `md.scalar-control` | Explain why voltage is scaled with frequency and what limits open-loop scalar control. |
| Synchronous machine: phasor diagram and power angle (`synchronous-machine-phasor-diagram-and-power-angle`) | `md.synchronous-machines` | Draw the phasor diagram of a round-rotor machine and relate power to the load angle. |
| PMSM: construction, flux linkage and back-EMF (`pmsm-construction-flux-and-back-emf`) | `md.pmsm` | Relate magnet flux linkage, pole pairs and speed to back-EMF and torque constant. |
| PMSM operating limits and field weakening (`pmsm-operating-limits-and-field-weakening`) | `md.pmsm` | Draw the current and voltage limits in the dq plane and find the base speed. |
| Space vectors and the dq equations of AC machines (`space-vectors-and-machine-dq-equations`) | `md.machine-dq-models` | Write the dq voltage and torque equations of a PMSM and an induction machine with a stated transform convention. |
| Field-oriented control of a PMSM (`field-oriented-control-of-pmsm`) | `md.foc` | Design decoupled dq current loops and a speed loop for a PMSM and simulate a speed reversal. |
| Field-oriented control of induction machines (`field-oriented-control-of-induction-machines`) | `md.foc` | Explain rotor-flux orientation, slip estimation and the difference between direct and indirect FOC. |
| MTPA, field weakening and position estimation (`mtpa-field-weakening-and-sensorless-estimation`) | `md.foc` | Choose dq current references for maximum torque per ampere and above base speed, and outline back-EMF position estimation. |

## Renewable Energy: deferred

| Lesson | Module | Learning objective |
| --- | --- | --- |
| Energy, power and conversion efficiency (`energy-power-and-conversion-efficiency`) | `re.conversion` | Compare energy sources by power density, capacity factor and conversion efficiency. |
| PV modules, strings and partial shading (`pv-modules-strings-and-partial-shading`) | `re.pv` | Predict the I-V curve of a shaded string with bypass diodes. |
| Maximum power point tracking (`maximum-power-point-tracking`) | `re.mppt` | Implement perturb-and-observe and incremental-conductance tracking on a converter-fed PV model. |
| Storage technologies and sizing (`storage-technologies-and-sizing`) | `re.storage` | Size storage by energy, power and cycle count for a given duty. |
| Battery models and state of charge (`battery-models-and-state-of-charge`) | `re.batteries` | Fit an equivalent-circuit battery model and estimate state of charge. |
| Battery management and charging (`battery-management-and-charging`) | `re.batteries` | Explain cell balancing, protection limits and constant-current constant-voltage charging. |
| Wind turbine power curve and control regions (`wind-turbine-power-and-control-regions`) | `re.wind` | Compute captured power from wind speed and power coefficient and explain pitch and speed control regions. |
| Wind generator and converter concepts (`wind-generator-and-converter-concepts`) | `re.wind` | Compare doubly-fed and full-converter wind turbines. |
| PV inverter architectures (`pv-inverter-architectures`) | `re.pv-systems` | Compare string, central and module-level conversion and state what the grid-side inverter controls. |
| Hosting capacity and voltage rise (`hosting-capacity-and-voltage-rise`) | `re.integration` | Estimate the voltage rise a PV plant causes on a feeder and how reactive power limits it. |
| A PV-storage hybrid system (`pv-storage-hybrid-system`) | `re.hybrid-systems` | Simulate the power balance of a PV-battery system over a day. |
| Rule-based and optimal dispatch (`rule-based-and-optimal-dispatch`) | `re.energy-management` | Schedule storage against a tariff with a rule and with a small optimisation. |
| A renewable system design study (`renewable-system-design-study`) | `re.system-design` | Size PV, storage and converter ratings for a site from load and resource data. |
