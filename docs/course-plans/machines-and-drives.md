# Electric Machines and Drives: course plan

This is the plan the writer of Electric Machines and Drives works from. It was made before any of its lessons was written and it stays
after they are: a lesson's block says what was intended, the lesson says what was done. `curriculum/map.json` holds
the same lessons in the same order, and `tests/test_course_plans.py` holds the two together: slug, module, title,
one-line objective and prerequisites of a planned entry are those of its block here, and a written lesson keeps the
module, the titles and the prerequisites its block names. How three writers work side by side, which files each owns
and what was learned from the first course is in [README.md](README.md).

Scope and order follow what university courses in the subject commonly cover, as judged for this repository. No
textbook was opened, quoted or followed for it, and every figure of the lessons is to be an original drawing.

## Scope and order

Sixteen lessons in eleven modules, in the order of the map. The course goes from torque and back-EMF of one coil, with the losses and ratings every machine is judged by, through the power transformer and the rotating field, to the DC machine and the first complete drive; then the induction machine and volts-per-hertz control; then the synchronous and the permanent-magnet machine, the dq model of the AC machines and field-oriented control with maximum torque per ampere and field weakening.

No module was merged or dropped. Against the earlier list (`docs/roadmap.md` says why for each): the transformer has one lesson, not two, because its circuit is already taught in Power Electronics; the two lessons on the limits of the permanent-magnet machine became one, placed after field-oriented control, where the plane of the two currents is at hand; position estimation without a sensor is not taken up; a lab without a lesson is not planned.

## Taught elsewhere, and not again here

- **The magnetic circuit, inductance and saturation:** `magnetic-circuits-and-inductance`, `fields-flux-and-induction` (Foundations).
- **The transformer as a circuit:** `transformer-design-for-converters` (Power Electronics). The lesson here adds the two tests, the losses and the regulation of a power transformer, on T1 of the course network.
- **Three-phase quantities:** `three-phase-fundamentals` (Power Systems).
- **The phasor diagram and the power angle of the synchronous machine:** `synchronous-generator-in-the-network` (Power Systems), taught once for both subjects. The lesson here says where its EMF and reactance come from and adds the reluctance torque.
- **The inverter, its modulation and its voltage limit:** `two-level-inverter-switching-states`, `sine-triangle-pwm`, `third-harmonic-injection-and-svm`.
- **The dq transform and the current loop:** `dq-frame-and-current-loop`. **Cascaded loops, limits and anti-windup:** `cascaded-loops-limits-and-anti-windup`. The drive lessons tune those loops on a machine; they do not teach them again.
- **Loss and temperature:** `thermal-networks-and-heatsink-selection`, `transient-thermal-design`.

## The running design: the course drive

Three machines and one inverter. A DC machine gives the simplest plant and the first complete drive. A 7.5 kW induction machine carries the equivalent circuit, volts-per-hertz and rotor-flux orientation. A permanent-magnet machine with buried magnets, sized for the 10 kW, 800 V inverter of the power-electronics course, carries the dq model, field-oriented control, maximum torque per ampere and field weakening; its inductances are chosen so that field weakening has a range of nearly constant power. Every machine drives a fan that asks for 80 % of the rated torque at rated speed, so that a drive has torque left to accelerate with, and the design says which current each drive is limited to. The transformer of the transformer lesson is T1 of the course network. `labs/machines-and-drives/drive_design.py` holds every number once, with the conventions of the dq quantities in its head.

`python labs/machines-and-drives/drive_design.py` prints the design; this is its output, and a test keeps it so:

```text
Inverter                               800 V DC link, 10 kW, 16.04 A RMS, 10.05 kHz
Inverter voltage limit                 461.9 V peak per phase (end of the linear range)
Loops                                  current loop crossover 502.5 Hz, speed loop crossover 50.25 Hz
Load                                   a fan: friction plus a torque with the square of speed, 80 % of the rated torque at rated speed; gear ratio 3 where a gear is used
DC machine                             400 V, 16 A, 1.5 Ohm, 20 mH, 2.4 V s/rad, 0.10 kg m2, friction 1.0 N m
DC machine, rated                      back-EMF 376 V, 1496 rpm, 38.4 N m in the air gap, 5.71 kW at the shaft
DC machine, losses                     armature 384 W, friction 157 W, iron 150 W, field 200 W: efficiency 86.5 %; thermal time constant 20 min
DC machine, limits                     no-load speed 1592 rpm, stall current 267 A; the drive limits the current to 16 A
DC machine, dynamics                   electrical 13.3 ms, mechanical 26.0 ms; kinetic energy at rated speed 1.23 kJ
Induction machine                      7.5 kW, 400 V, 50 Hz, 4 poles, star
Induction machine, circuit             R_s 0.60 Ohm, R_r' 0.50 Ohm, L_ls 4.0 mH, L_lr' 4.0 mH, L_m 108 mH; core loss 1000 Ohm across the terminals
Induction machine, losses              core 160 W, friction and windage 75 W; inertia 0.05 kg m2
Induction machine, rated               slip 2.84 %, 1457 rpm, 14.29 A, power factor 0.840, 8.31 kW in, efficiency 90.2 %
Induction machine, torque              rated 49.6 N m in the air gap, 49.1 N m at the shaft; breakdown 153 N m at slip 19.7 %; start 65.2 N m at 85.8 A
Induction machine, field               synchronous speed 1500 rpm; rotor time constant 224 ms
PM machine                             8 poles, 0.25 Wb, L_d 6 mH, L_q 10 mH, 0.5 Ohm, 0.006 kg m2
PM machine, rated                      30 N m, 3000 rpm (200 Hz), 9.42 kW; 20 A peak (14.14 A RMS) on the q axis, 1.5 N m/A
PM machine, rated voltages             back-EMF 314 V; v_d -251 V, v_q 324 V, 410.2 V peak per phase in all
PM machine, reactances at rated speed  7.54 Ohm on the d axis, 12.57 Ohm on the q axis
PM machine, current limit              22.68 A peak (the inverter's 16.04 A RMS): 34.02 N m on the q axis alone, 35.99 N m at i_d -6.77 A, i_q 21.65 A
PM machine, voltage limit              base speed 3386 rpm at rated torque with i_d = 0, 3582 rpm at the current limit; characteristic current 41.7 A; no-load limit 9679 rpm
PM machine, largest torque             36.0 N m at 3000 rpm; 34.9 N m at 4000 rpm; 29.3 N m at 5000 rpm; 23.4 N m at 6000 rpm (within the current and the voltage of the inverter, which is more than the 10 kW of its operating point)
Transformer                            T1 of the course network: 100 kVA, 11 kV / 400 V, 4 % impedance, 200 W no load, 1000 W load loss
```

**Rules for the labs.** A lab of this subject imports `drive_design` and takes every parameter of the machines, the inverter and the loops from it; it restates none. A lesson that needs a variation (another rotor resistance, another speed-loop crossover) makes it an argument of its lab with the course drive as the default. A parameter that a lesson needs and the design does not hold is asked for and added to the design, not to a lab. Where a lesson needs a load, it is the fan load of the design; the field-weakening lesson shows the largest torque at each speed and needs none. The dq convention is the one stated in the design module: the scaling of the inverter lessons, with the d axis on the rotor flux, where the inverter lessons have it on the source voltage; a lesson states it where it first uses it. Currents of the dq plane are peak values and are called so; ratings are RMS. Torques of the induction machine are air-gap torques unless the shaft is named. Nothing is a measurement and no nameplate is a real one.

## Lessons

Each lesson is a picture-first lesson in English and Chinese (`templates/lesson-template-visual.md`, `docs/curriculum-guide.md`). The worked example and the interactive figure named here are the ones the lesson carries; the numbers quoted are what the running design gives, and the lab of the lesson computes them again.

### 1. `force-torque-and-back-emf`

- **Title:** Force, torque and back-EMF: one coil in a field · 力、转矩与反电动势：磁场中的一个线圈
- **Module:** `md.electromechanics`
- **In one line:** Compute the torque and the induced voltage of a simple machine and show that electrical and mechanical power balance.
- **The reader can:**
  1. compute the force on a conductor and the torque of a coil that carries current in a field
  2. compute the voltage induced in the moving coil and show that the torque constant and the back-EMF constant are one number
  3. tell motor from generator by the direction of the power
  4. compute the torque of an inductance that changes with angle: reluctance torque
- **Prerequisites:** `fields-flux-and-induction`, `magnetic-circuits-and-inductance`
- **Worked example:** The DC machine of the course drive: 2.4 V s/rad, so 16 A give 38.4 N m and 156.7 rad/s give 376 V; 6.0 kW on both sides of the air gap.
- **Interactive figure:** Rotor angle, twelve steps of 30°: torque and induced voltage of one coil, and what the commutator makes of them.
- **Batch:** 1

### 2. `losses-efficiency-and-ratings-of-machines`

- **Title:** Losses, efficiency and ratings: what a nameplate promises · 损耗、效率与额定值：铭牌承诺了什么
- **Module:** `md.electromechanics`
- **In one line:** Separate the losses of a machine and say what its ratings limit.
- **The reader can:**
  1. separate copper, iron and mechanical losses and say how each grows with load and speed
  2. compute efficiency from the losses at a load
  3. say what each rating limits: temperature, insulation, saturation, mechanical strength
  4. compute how long an overload may last from a thermal time constant
- **Prerequisites:** `force-torque-and-back-emf`, `thermal-networks-and-heatsink-selection`
- **Worked example:** The DC machine of the course drive at its rated point: 384 W in the armature, 157 W of friction, 150 W in the iron and 200 W for the field beside 5.71 kW at the shaft: 86.5 %. Its winding follows the loss with a time constant of 20 min.
- **Interactive figure:** Overload, eight steps from 1.1 to 2.5 times the rated current: the temperature of the winding against time and how long the overload may last.
- **Batch:** 1

### 3. `transformer-tests-losses-and-regulation`

- **Title:** The power transformer: tests, losses and regulation · 电力变压器：试验、损耗与电压调整率
- **Module:** `md.transformers`
- **In one line:** Obtain the equivalent circuit of a transformer from two tests and compute its efficiency and regulation.
- **The reader can:**
  1. refer the equivalent circuit of a transformer to one winding and state it in per cent of the rating
  2. obtain its parameters from the open-circuit test and the short-circuit test
  3. compute the efficiency against load and find the load of best efficiency
  4. compute the voltage regulation at a power factor
- **Prerequisites:** `transformer-design-for-converters`, `phasors-impedance-and-ac-power`
- **Worked example:** T1 of the course network: 200 W and 1.5 % current on open circuit, 4 % voltage and 1000 W on short circuit; 98.7 % at full load and power factor 0.9, best at 45 % load, regulation 2.6 %.
- **Interactive figure:** Load, eleven steps from 0 to 125 %: the efficiency and the two losses.
- **Batch:** 1

### 4. `windings-mmf-and-the-rotating-field`

- **Title:** Windings and the rotating field · 绕组与旋转磁场
- **Module:** `md.rotating-fields`
- **In one line:** Show that three windings 120 degrees apart carrying balanced currents make a field that rotates at synchronous speed.
- **The reader can:**
  1. sketch the magnetomotive force of one phase winding round the air gap and name its fundamental
  2. show that three windings 120° apart with balanced currents make a field of constant size that turns at synchronous speed
  3. compute the synchronous speed from frequency and pole pairs, and reverse the field by swapping two phases
  4. relate the turning field to the space vector of the inverter lessons
- **Prerequisites:** `three-phase-fundamentals`, `magnetic-circuits-and-inductance`, `force-torque-and-back-emf`, `two-level-inverter-switching-states`
- **Worked example:** The two AC machines of the course drive: four poles at 50 Hz turn the field at 1500 rpm, eight poles at 200 Hz at 3000 rpm.
- **Interactive figure:** Time within one period, twelve steps of 30°: the three phase contributions and their sum moving round the air gap.
- **Batch:** 1

### 5. `dc-machine-model-and-torque-speed-curve`

- **Title:** The DC machine: armature circuit and torque-speed line · 直流电机：电枢回路与机械特性
- **Module:** `md.dc-machines`
- **In one line:** Use the armature circuit and the machine constant to predict speed, torque and current at a load.
- **The reader can:**
  1. say what the commutator does and write the equation of the armature circuit
  2. predict speed, current and torque at a load from voltage, resistance and machine constant
  3. draw the torque-speed line and move it with the armature voltage and with the field
  4. compute the start: the electrical and the mechanical time constant
- **Prerequisites:** `force-torque-and-back-emf`, `capacitors-inductors-and-rc-rl-transients`
- **Worked example:** The DC machine of the course drive: 400 V and 16 A give 376 V of back-EMF, 1496 rpm and 38.4 N m; 1592 rpm at no load and 267 A at standstill, which is why it is never switched on directly.
- **Interactive figure:** Armature voltage, nine steps from 0 to 400 V: the torque-speed line slides, and the operating point on the fan load with it.
- **Batch:** 2

### 6. `mechanical-load-and-four-quadrant-operation`

- **Title:** The mechanical side: load, inertia and four quadrants · 机械侧：负载、转动惯量与四象限运行
- **Module:** `md.drive-systems`
- **In one line:** Write the equation of motion of a drive and identify motoring and braking quadrants.
- **The reader can:**
  1. write the equation of motion and find the time a drive takes to change its speed
  2. describe the kinds of load torque and find the operating point where the two curves meet, and whether it is stable
  3. identify the four quadrants and the direction of power in each, and say where braking energy goes
  4. refer an inertia and a torque through a gear
- **Prerequisites:** `dc-machine-model-and-torque-speed-curve`, `rates-areas-and-first-order-equations`
- **Worked example:** The DC machine of the course drive with its fan load, which asks for 80 % of the rated torque at rated speed, and 0.10 kg m²: the run-up to rated speed under the 16 A limit, and the 1.23 kJ of kinetic energy that braking has to take out of the drive.
- **Interactive figure:** Current limit of the drive, seven steps from 10 A to 16 A: speed against time during a start, and the limit below which the drive never reaches rated speed.
- **Batch:** 2

### 7. `dc-drive-with-cascaded-control`

- **Title:** The DC drive: a current loop inside a speed loop · 直流调速系统：电流内环与转速外环
- **Module:** `md.drive-systems`
- **In one line:** Design the inner current loop and the outer speed loop of a chopper-fed DC drive.
- **The reader can:**
  1. draw the drive: chopper, machine, load and the two loops, and say why the current loop is the inner one
  2. tune the current controller on the armature circuit for the crossover of the course
  3. tune the speed controller a decade below it with the inertia as the plant, and read the phase margin
  4. set the current limit with anti-windup and follow a start and a load step
- **Prerequisites:** `mechanical-load-and-four-quadrant-operation`, `cascaded-loops-limits-and-anti-windup`, `single-phase-inverter-and-pwm`
- **Worked example:** The DC machine of the course drive on two legs of the inverter: a current loop at 502.5 Hz needs 63.1 Ω of proportional gain, a speed loop at 50.25 Hz needs 13.2 A s/rad; the start under the 16 A limit.
- **Interactive figure:** Crossover of the speed loop, eight steps from 5 Hz to 150 Hz: the speed after a load step and the phase margin.
- **Batch:** 2

### 8. `induction-machine-slip-and-equivalent-circuit`

- **Title:** The induction machine: slip and the equivalent circuit · 感应电机：转差率与等效电路
- **Module:** `md.induction-machines`
- **In one line:** Explain slip and compute current, torque and efficiency from the per-phase equivalent circuit.
- **The reader can:**
  1. explain how the turning field induces the rotor currents and why torque needs slip
  2. build the per-phase equivalent circuit as a transformer whose secondary resistance depends on slip
  3. compute current, power factor, torque and efficiency at a slip, and follow the power from the terminals to the shaft
  4. read a nameplate against the circuit
- **Prerequisites:** `windings-mmf-and-the-rotating-field`, `transformer-tests-losses-and-regulation`
- **Worked example:** The induction machine of the course drive at 7.5 kW: slip 2.84 %, 1457 rpm, 14.3 A, power factor 0.840, 49.1 N m at the shaft, efficiency 90.2 %.
- **Interactive figure:** Slip, ten steps from 0.5 % to 10 %: the power from the terminals to the shaft and the losses on the way.
- **Batch:** 2

### 9. `induction-machine-torque-speed-and-starting`

- **Title:** The torque-speed curve, starting and the two tests · 机械特性、起动与两项试验
- **Module:** `md.induction-machines`
- **In one line:** Draw the torque-speed curve from the machine parameters and say how two tests give them.
- **The reader can:**
  1. derive the torque-speed curve with a Thévenin equivalent and find the breakdown torque and its slip
  2. compute the starting current and torque and compare the ways of starting
  3. say how the no-load test and the locked-rotor test give the parameters, as the two tests of the transformer do
  4. name the regions of the curve: motor, generator, brake
- **Prerequisites:** `induction-machine-slip-and-equivalent-circuit`, `circuit-analysis-methods`
- **Worked example:** The induction machine of the course drive: breakdown at 153 N m in the air gap and a slip of 19.7 %; a direct start draws 85.8 A, six times the rated current, for 65 N m.
- **Interactive figure:** Rotor resistance, eight steps from 0.25 Ω to 2 Ω: the torque-speed curve, whose breakdown torque stays while its slip moves.
- **Batch:** 2

### 10. `volts-per-hertz-control`

- **Title:** Volts-per-hertz control: changing the speed and keeping the flux · 恒压频比控制：变速而保持磁通
- **Module:** `md.scalar-control`
- **In one line:** Explain why voltage is scaled with frequency and what limits open-loop scalar control.
- **The reader can:**
  1. explain why a constant ratio of voltage to frequency keeps the flux, and draw the family of torque-speed curves it gives
  2. compute the voltage boost that the stator resistance asks for at low frequency
  3. describe the region of constant torque and the region above rated frequency, where the voltage stays at the rated value of the machine and the flux falls
  4. state what open-loop control cannot do: hold the speed under load, answer fast
- **Prerequisites:** `induction-machine-torque-speed-and-starting`, `mechanical-load-and-four-quadrant-operation`, `third-harmonic-injection-and-svm`
- **Worked example:** The induction machine of the course drive at 25 Hz and 200 V: the breakdown torque with and without the boost for the stator resistance, and the speed on the fan load.
- **Interactive figure:** Frequency, twelve steps from 5 Hz to 60 Hz: the torque-speed curve and the operating point on the fan load.
- **Batch:** 3

### 11. `synchronous-machine-field-and-reluctance-torque`

- **Title:** The synchronous machine: a rotor locked to the field · 同步电机：与旋转磁场同步的转子
- **Module:** `md.synchronous-machines`
- **In one line:** Explain where the EMF, the synchronous reactance and the two torques of a synchronous machine come from.
- **The reader can:**
  1. explain how the field of the rotor and the field of the stator make a torque that depends on the angle between them, and why the rotor must turn at synchronous speed
  2. say where the EMF and the synchronous reactance of the network model come from
  3. add the reluctance torque of a rotor whose two axes differ, and the two reactances that describe it
  4. describe the machine as a motor: excitation and power factor, starting and synchronising
- **Prerequisites:** `windings-mmf-and-the-rotating-field`, `synchronous-generator-in-the-network`
- **Worked example:** The permanent-magnet machine of the course drive read as a synchronous machine at 200 Hz: 7.5 Ω on the d axis, 12.6 Ω on the q axis. With buried magnets the d axis has the smaller reactance, the reverse of a wound rotor with salient poles, so the reluctance torque adds beyond 90° of load angle and the sum peaks there.
- **Interactive figure:** Load angle, twelve steps from 0° to 165°: the torque of the excitation, the reluctance torque and their sum.
- **Batch:** 3

### 12. `pmsm-construction-flux-and-back-emf`

- **Title:** The permanent-magnet machine: magnets, flux linkage and back-EMF · 永磁同步电机：磁体、磁链与反电动势
- **Module:** `md.pmsm`
- **In one line:** Relate magnet flux linkage, pole pairs and speed to back-EMF and torque constant.
- **The reader can:**
  1. tell a rotor with surface magnets from one with buried magnets and say what each means for the two inductances
  2. relate flux linkage, pole pairs and speed to the back-EMF and to the torque constant
  3. compute the torque of a current on the q axis and say what a current on the d axis adds
  4. read the ratings against the DC-link voltage of the inverter
- **Prerequisites:** `synchronous-machine-field-and-reluctance-torque`, `third-harmonic-injection-and-svm`, `dq-frame-and-current-loop`
- **Worked example:** The permanent-magnet machine of the course drive: 0.25 Wb and four pole pairs give 1.5 N m/A; 30 N m takes 20 A peak (14.1 A RMS) on the q axis; at 3000 rpm the back-EMF is 314 V peak per phase against the 462 V the inverter can give.
- **Interactive figure:** Speed, twelve steps from 500 rpm to 6000 rpm: the back-EMF against the voltage the inverter can give.
- **Batch:** 3

### 13. `space-vectors-and-machine-dq-equations`

- **Title:** dq models of AC machines: the machine as two DC circuits · 交流电机的 dq 模型：把电机看成两个直流回路
- **Module:** `md.machine-dq-models`
- **In one line:** Write the dq voltage and torque equations of a permanent-magnet machine with a stated convention, and say what changes for the induction machine.
- **The reader can:**
  1. apply the transform of the inverter lessons to the stator of a machine, with the rotor angle and a stated convention
  2. write the dq voltage equations of the permanent-magnet machine and name the three kinds of term
  3. write the torque in dq and separate the torque of the magnets from the reluctance torque
  4. say what changes for the induction machine: no magnet stands behind its flux, a stator current builds it and it follows that current with the rotor time constant
- **Prerequisites:** `pmsm-construction-flux-and-back-emf`, `induction-machine-slip-and-equivalent-circuit`
- **Worked example:** The permanent-magnet machine of the course drive at 30 N m and 3000 rpm with no d-axis current: −251 V and 324 V on the two axes, 410.2 V in all, inside the 461.9 V of the inverter.
- **Interactive figure:** Speed, seven steps from 0 to 3000 rpm: the voltage vector in the dq plane built from its terms, against the circle of the inverter.
- **Batch:** 4

### 14. `field-oriented-control-of-pmsm`

- **Title:** Field-oriented control of the permanent-magnet machine · 永磁同步电机的磁场定向控制
- **Module:** `md.foc`
- **In one line:** Design decoupled dq current loops and a speed loop for a permanent-magnet machine and simulate a start.
- **The reader can:**
  1. draw the structure: position, transforms, two current loops, decoupling, modulator
  2. tune the two current controllers for the crossover of the course and add decoupling and the back-EMF as feed-forward
  3. close the speed loop a decade below with a torque limit and anti-windup
  4. simulate a start and a load step and read the two currents
- **Prerequisites:** `space-vectors-and-machine-dq-equations`, `dc-drive-with-cascaded-control`
- **Worked example:** The permanent-magnet machine of the course drive: proportional gains of 18.9 Ω and 31.6 Ω for the two axes at 502.5 Hz, 1.26 A s/rad for a speed loop at 50.25 Hz, and the start to 3000 rpm on the fan load under the current limit of 22.7 A peak.
- **Interactive figure:** Speed at which a torque step arrives, seven steps from 0 to 3000 rpm: the two currents without decoupling, where the disturbance grows with speed.
- **Batch:** 4

### 15. `mtpa-and-field-weakening`

- **Title:** More torque per ampere, more speed per volt: MTPA and field weakening · 最大转矩电流比与弱磁控制
- **Module:** `md.foc`
- **In one line:** Choose the dq current references for the most torque per ampere and for speeds above base speed.
- **The reader can:**
  1. draw the current limit and the voltage limit in the plane of the two currents and say how the voltage limit shrinks with speed
  2. find the current angle of most torque per ampere and what it gains over a current on the q axis alone
  3. find the base speed and the current references above it, and the largest torque at a speed
  4. state the risk at high speed: the back-EMF against the DC link if the inverter stops switching
- **Prerequisites:** `field-oriented-control-of-pmsm`
- **Worked example:** The permanent-magnet machine of the course drive at the current limit of 22.7 A peak: 34.0 N m on the q axis alone, 36.0 N m at −6.8 A and 21.6 A; base speed 3386 rpm at rated torque; 29.3 N m at 5000 rpm and 23.4 N m at 6000 rpm, nearly constant power; at 9000 rpm the back-EMF alone is twice what the DC link can take.
- **Interactive figure:** Speed, twelve steps from 2500 rpm to 8000 rpm: the voltage limit closing over the current limit and the point of largest torque moving along it.
- **Batch:** 4

### 16. `field-oriented-control-of-induction-machines`

- **Title:** Field-oriented control of the induction machine · 感应电机的磁场定向控制
- **Module:** `md.foc`
- **In one line:** Explain rotor-flux orientation and the slip relation of indirect field-oriented control.
- **The reader can:**
  1. explain why the controller must compute where the rotor flux is, and how it does so from the two currents and the speed
  2. compute the flux current, the torque current and the slip frequency that keeps the orientation
  3. show what a wrong rotor time constant in the controller does to torque and flux
  4. compare the result with volts-per-hertz control, and direct with indirect orientation
- **Prerequisites:** `field-oriented-control-of-pmsm`, `volts-per-hertz-control`
- **Worked example:** The induction machine of the course drive: a rotor time constant of 0.224 s, the flux current and the torque current of the rated point, and the slip frequency that belongs to them.
- **Interactive figure:** Error of the rotor time constant in the controller, seven steps from half to twice the true value: the torque that is produced for the same reference.
- **Batch:** 4

## Batches

One pull request per batch, in this order; a batch is merged when the lessons it needs from another new subject are on main.

| Batch | Lessons | Needs on main from another new subject |
| --- | --- | --- |
| 1 | `force-torque-and-back-emf`, `losses-efficiency-and-ratings-of-machines`, `transformer-tests-losses-and-regulation`, `windings-mmf-and-the-rotating-field` | nothing |
| 2 | `dc-machine-model-and-torque-speed-curve`, `mechanical-load-and-four-quadrant-operation`, `dc-drive-with-cascaded-control`, `induction-machine-slip-and-equivalent-circuit`, `induction-machine-torque-speed-and-starting` | nothing |
| 3 | `volts-per-hertz-control`, `synchronous-machine-field-and-reluctance-torque`, `pmsm-construction-flux-and-back-emf` | `synchronous-generator-in-the-network` (Power Systems, batch 1) |
| 4 | `space-vectors-and-machine-dq-equations`, `field-oriented-control-of-pmsm`, `mtpa-and-field-weakening`, `field-oriented-control-of-induction-machines` | nothing |

## Terms

The Chinese edition uses these words for these terms, in every lesson and every figure of the subject.

| English | Chinese |
| --- | --- |
| back-EMF | 反电动势 |
| torque constant | 转矩常数 |
| armature | 电枢 |
| commutator | 换向器 |
| magnetomotive force | 磁动势 |
| rotating field | 旋转磁场 |
| synchronous speed | 同步转速 |
| pole pairs | 极对数 |
| slip; slip at breakdown | 转差率；临界转差率 |
| breakdown torque | 最大转矩 |
| torque-speed characteristic | 机械特性 |
| no-load test, locked-rotor test | 空载试验、堵转试验 |
| converter | 变换器 |
| DC drive | 直流调速系统 |
| open-circuit test, short-circuit test | 空载试验、短路试验 |
| voltage regulation | 电压调整率 |
| volts-per-hertz control | 恒压频比控制 |
| flux linkage | 磁链 |
| salient pole | 凸极 |
| reluctance torque | 磁阻转矩 |
| field-oriented control | 磁场定向控制 |
| field weakening | 弱磁 |
| maximum torque per ampere (MTPA) | 最大转矩电流比（MTPA） |
| base speed | 基速 |
| four quadrants | 四象限 |
| moment of inertia | 转动惯量 |
| rotor time constant | 转子时间常数 |
| rotor-flux orientation | 转子磁链定向 |
| permanent-magnet synchronous machine | 永磁同步电机 |
| induction machine (also 异步电机) | 感应电机 |
| nameplate | 铭牌 |
| course drive; course network | 课程传动系统；课程电网 |
| air gap | 气隙 |
| brush | 电刷 |
| motor; generator | 电动机；发电机 |
| stator; rotor | 定子；转子 |
| copper loss; iron loss, core loss | 铜耗；铁耗 |
| no-load loss; load loss | 空载损耗；负载损耗 |
| excitation (field) | 励磁 |
| temperature rise | 温升 |
| thermal time constant | 热时间常数 |
| overload | 过载 |
| insulation class; duty type | 绝缘等级；工作制 |
| magnetising reactance | 励磁电抗 |
| refer (to a winding) | 折算 |
| per unit | 标幺值 |
| lagging; leading | 滞后；超前 |
| fundamental; harmonic | 基波；谐波 |
| pulsating field | 脉振磁场 |
| space vector | 空间矢量 |
| electrical angle | 电角度 |
| the drive (converter and controller) | 驱动器 |
| operating point | 工作点 |
| no-load speed; stall current, stall torque | 空载转速；堵转电流、堵转转矩 |
| electrical, mechanical time constant | 电气时间常数、机械时间常数 |
| equation of motion | 运动方程 |
| load torque | 负载转矩 |
| current limit (of a reference) | 电流限幅 |
| kinetic energy | 动能 |
| gear ratio | 传动比 |
| chopper; full bridge; DC link | 斩波器；全桥；直流母线 |
| current loop, speed loop | 电流环、转速环 |
| crossover frequency; phase margin | 穿越频率；相位裕度 |
| anti-windup; clamping | 抗饱和；停止积分 |
| equivalent circuit | 等效电路 |
| leakage reactance | 漏电抗 |
| air-gap power | 气隙功率 |
| starting current, starting torque | 起动电流、起动转矩 |
| wound rotor; cage | 绕线转子；笼型转子 |
| plugging (brake region) | 反接制动 |
| Thévenin equivalent | 戴维南等效电路 |
| boost (of the voltage at low frequency) | 低频电压补偿 |
| friction and windage | 摩擦与通风损耗 |
| constant-torque region; constant power | 恒转矩区；恒功率 |
| open-loop control | 开环控制 |
| load angle, power angle | 功角 |
| torque of the excitation | 励磁转矩 |
| round rotor | 隐极转子 |
| field winding | 励磁绕组 |
| out of step; pull into step | 失步；牵入同步 |
| surface magnets; buried magnets | 表贴式永磁体；内置式永磁体 |
| d axis; q axis | d 轴；q 轴 |
| back-EMF constant | 反电动势常数 |
| peak per phase; RMS per phase; line-to-line RMS | 每相峰值；每相有效值；线电压有效值 |
| cross-coupling; decoupling | 交叉耦合；解耦 |
| feed-forward | 前馈 |
| resistive drop | 电阻压降 |
| amplitude-invariant (transform) | 等幅值（变换） |
| motor convention | 电动机惯例 |
| position sensor | 位置传感器 |
| current reference | 电流给定 |
| torque of the magnets | 永磁转矩 |
| current limit, voltage limit (in the plane of the two currents) | 电流极限、电压极限 |
| characteristic current | 特征电流 |
| flux current; torque current | 励磁电流；转矩电流 |
| slip frequency | 转差频率 |
| indirect, direct orientation | 间接定向、直接定向 |
