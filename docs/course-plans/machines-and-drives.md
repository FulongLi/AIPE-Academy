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

Three machines and one inverter. A DC machine gives the simplest plant and the first complete drive. A 7.5 kW induction machine carries the equivalent circuit, volts-per-hertz and rotor-flux orientation. A permanent-magnet machine with buried magnets, sized so that it uses the 10 kW, 800 V inverter of the power-electronics course fully, carries the dq model, field-oriented control, maximum torque per ampere and field weakening. The transformer of the transformer lesson is T1 of the course network. `labs/machines-and-drives/drive_design.py` holds every number once, with the conventions of the dq quantities in its head.

`python labs/machines-and-drives/drive_design.py` prints the design; this is its output, and a test keeps it so:

```text
Inverter                               800 V DC link, 10 kW, 16.04 A RMS, 10.05 kHz
Inverter voltage limit                 461.9 V peak per phase (end of the linear range)
Loops                                  current loop crossover 502.5 Hz, speed loop crossover 50.25 Hz
DC machine                             400 V, 16 A, 1.5 Ohm, 20 mH, 2.4 V s/rad, 0.10 kg m2, friction 1.0 N m
DC machine, rated                      back-EMF 376 V, 1496 rpm, 38.4 N m, 5.86 kW at the shaft
DC machine, limits                     no-load speed 1592 rpm, stall current 267 A
DC machine, time constants             electrical 13.3 ms, mechanical 26.0 ms
Induction machine                      7.5 kW, 400 V, 50 Hz, 4 poles, star
Induction machine, circuit             R_s 0.60 Ohm, R_r' 0.50 Ohm, L_ls 4.0 mH, L_lr' 4.0 mH, L_m 108 mH
Induction machine, losses              core 150 W, friction and windage 75 W; inertia 0.05 kg m2
Induction machine, rated               slip 2.84 %, 1457 rpm, 14.09 A, power factor 0.835, 49.1 N m, efficiency 90.3 %
Induction machine, curve               synchronous speed 1500 rpm, breakdown 153 N m at slip 19.7 %, start 65.2 N m at 85.7 A
PM machine                             8 poles, 0.30 Wb, L_d 4 mH, L_q 10 mH, 0.5 Ohm, 0.006 kg m2
PM machine, rated                      30 N m, 3000 rpm (200 Hz), 9.42 kW, 12 A RMS
PM machine, rated torque with i_d = 0  i_q 16.67 A peak; back-EMF 377 V, terminal 438.6 V peak per phase
PM machine, voltage limit              base speed 3213 rpm at rated torque; no-load limit 4750 rpm with rated current against the magnets
PM machine, rated current              30.55 N m with i_d = 0; 32.11 N m at i_d -4.83 A, i_q 16.27 A
Transformer                            T1 of the course network: 100 kVA, 11 kV / 400 V, 4 % impedance, 200 W no load, 1000 W load loss
```

**Rules for the labs.** A lab of this subject imports `drive_design` and takes every parameter of the machines, the inverter and the loops from it; it restates none. A lesson that needs a variation (another rotor resistance, another speed-loop crossover) makes it an argument of its lab with the course drive as the default. The load of every machine is the fan load of the design. The dq convention is the one stated in the design module, which is the one of the inverter lessons; a lesson states it where it first uses it. Nothing is a measurement and no nameplate is a real one.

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
- **Worked example:** The DC machine of the course drive: 2.4 V s/rad, so 16 A give 38.4 N m and 156.7 rad/s give 376 V; 6.0 kW on both sides.
- **Interactive figure:** Rotor angle, twelve steps of 30°: torque and induced voltage of one coil, and what the commutator makes of them.
- **Batch:** 1

### 2. `losses-efficiency-and-ratings-of-machines`

- **Title:** Losses, efficiency and ratings: what a nameplate promises · 损耗、效率与额定值：铭牌承诺了什么
- **Module:** `md.electromechanics`
- **In one line:** Separate the losses of a machine and say what its ratings limit.
- **The reader can:**
  1. separate copper, iron and mechanical losses and say how each grows with load and speed
  2. compute efficiency from the losses at a load and find the load of best efficiency
  3. say what each rating limits: temperature, insulation, saturation, mechanical strength
  4. compute how long an overload may last from a thermal time constant
- **Prerequisites:** `force-torque-and-back-emf`, `thermal-networks-and-heatsink-selection`
- **Worked example:** The DC machine of the course drive at its rated point: 384 W in the armature and 157 W of friction beside 5.86 kW at the shaft: 91.6 %; twice the current gives four times the copper loss.
- **Interactive figure:** Load, eleven steps from 0 to 125 % of rated torque: the losses stacked and the efficiency.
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
- **Prerequisites:** `three-phase-fundamentals`, `magnetic-circuits-and-inductance`, `force-torque-and-back-emf`
- **Worked example:** The two AC machines of the course drive: four poles at 50 Hz turn the field at 1500 rpm, eight poles at 200 Hz at 3000 rpm.
- **Interactive figure:** Time within one period, twelve steps of 30°: the three phase contributions and their sum moving round the air gap.
- **Batch:** 1

### 5. `dc-machine-model-and-torque-speed-curve`

- **Title:** The DC machine: armature circuit and torque-speed line · 直流电机：电枢回路与转矩-转速特性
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
- **Worked example:** The DC machine of the course drive with its fan load and 0.10 kg m²: the run-up to 1496 rpm at rated torque, and the 1.23 kJ that braking sends back to the DC link.
- **Interactive figure:** Torque limit of the drive, seven steps from 10 N m to 40 N m: speed against time during a start.
- **Batch:** 2

### 7. `dc-drive-with-cascaded-control`

- **Title:** The DC drive: a current loop inside a speed loop · 直流驱动：电流内环与转速外环
- **Module:** `md.drive-systems`
- **In one line:** Design the inner current loop and the outer speed loop of a chopper-fed DC drive.
- **The reader can:**
  1. draw the drive: chopper, machine, load and the two loops, and say why the current loop is the inner one
  2. tune the current controller on the armature circuit for the crossover of the course
  3. tune the speed controller a decade below it with the inertia as the plant, and read the phase margin
  4. set the current limit with anti-windup and follow a start and a load step
- **Prerequisites:** `mechanical-load-and-four-quadrant-operation`, `cascaded-loops-limits-and-anti-windup`
- **Worked example:** The DC machine of the course drive: a current loop at 502.5 Hz needs 63.1 Ω of proportional gain, a speed loop at 50.25 Hz needs 13.2 A s/rad; the start under the 16 A limit.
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
- **Worked example:** The induction machine of the course drive at 7.5 kW: slip 2.84 %, 1457 rpm, 14.1 A, power factor 0.835, 49.1 N m, efficiency 90.3 %.
- **Interactive figure:** Slip, ten steps from 0.5 % to 10 %: the power from the terminals to the shaft and the losses on the way.
- **Batch:** 2

### 9. `induction-machine-torque-speed-and-starting`

- **Title:** The torque-speed curve, starting and the two tests · 转矩-转速曲线、起动与两项试验
- **Module:** `md.induction-machines`
- **In one line:** Draw the torque-speed curve from the machine parameters and obtain them from two tests.
- **The reader can:**
  1. derive the torque-speed curve with a Thévenin equivalent and find the breakdown torque and its slip
  2. compute the starting current and torque and compare the ways of starting
  3. obtain the parameters from the no-load test and the locked-rotor test
  4. name the regions of the curve: motor, generator, brake
- **Prerequisites:** `induction-machine-slip-and-equivalent-circuit`, `circuit-analysis-methods`
- **Worked example:** The induction machine of the course drive: breakdown at 153 N m and a slip of 19.7 %; a direct start draws 85.7 A, six times the rated current, for 65 N m.
- **Interactive figure:** Rotor resistance, eight steps from 0.25 Ω to 2 Ω: the torque-speed curve, whose breakdown torque stays while its slip moves.
- **Batch:** 2

### 10. `volts-per-hertz-control`

- **Title:** Volts-per-hertz control: changing the speed and keeping the flux · 恒压频比控制：变速而保持磁通
- **Module:** `md.scalar-control`
- **In one line:** Explain why voltage is scaled with frequency and what limits open-loop scalar control.
- **The reader can:**
  1. explain why a constant ratio of voltage to frequency keeps the flux, and draw the family of torque-speed curves it gives
  2. compute the voltage boost that the stator resistance asks for at low frequency
  3. describe the region of constant torque and the region above base frequency, where the inverter has no more voltage
  4. state what open-loop control cannot do: hold the speed under load, answer fast
- **Prerequisites:** `induction-machine-torque-speed-and-starting`, `third-harmonic-injection-and-svm`
- **Worked example:** The induction machine of the course drive at 25 Hz and 200 V: the breakdown torque with and without boost, and the speed at rated torque.
- **Interactive figure:** Frequency, twelve steps from 5 Hz to 75 Hz: the torque-speed curve and the operating point on the fan load.
- **Batch:** 3

### 11. `synchronous-machine-field-and-reluctance-torque`

- **Title:** The synchronous machine: a rotor locked to the field · 同步电机：与旋转磁场同步的转子
- **Module:** `md.synchronous-machines`
- **In one line:** Explain where the EMF, the synchronous reactance and the two torques of a synchronous machine come from.
- **The reader can:**
  1. explain how the field of the rotor and the field of the stator make a torque that depends on the angle between them, and why the rotor must turn at synchronous speed
  2. say where the EMF and the synchronous reactance of the network model come from
  3. add the reluctance torque of a salient rotor and the two reactances that describe it
  4. describe the machine as a motor: excitation and power factor, starting and synchronising
- **Prerequisites:** `windings-mmf-and-the-rotating-field`, `synchronous-generator-in-the-network`
- **Worked example:** The permanent-magnet machine of the course drive read as a salient synchronous machine at 200 Hz: 5.0 Ω on the d axis, 12.6 Ω on the q axis; the two torques against the load angle and where their sum peaks.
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
- **Prerequisites:** `synchronous-machine-field-and-reluctance-torque`, `two-level-inverter-switching-states`
- **Worked example:** The permanent-magnet machine of the course drive: 0.30 Wb and four pole pairs give 1.8 N m/A; 30 N m takes 16.7 A; at 3000 rpm the back-EMF is 377 V against the 462 V the inverter can give.
- **Interactive figure:** Speed, ten steps from 0 to 4500 rpm: the back-EMF against the voltage the inverter can give.
- **Batch:** 3

### 13. `space-vectors-and-machine-dq-equations`

- **Title:** dq models of AC machines: the machine as two DC circuits · 交流电机的 dq 模型：把电机看成两个直流回路
- **Module:** `md.machine-dq-models`
- **In one line:** Write the dq voltage and torque equations of a permanent-magnet and an induction machine with a stated convention.
- **The reader can:**
  1. apply the transform of the inverter lessons to the stator of a machine, with the rotor angle and a stated convention
  2. write the dq voltage equations of the permanent-magnet machine and name the three kinds of term
  3. write the torque in dq and separate the torque of the magnets from the reluctance torque
  4. write the induction machine in the frame of its rotor flux: the flux follows one current slowly, the torque the other at once
- **Prerequisites:** `pmsm-construction-flux-and-back-emf`, `induction-machine-slip-and-equivalent-circuit`, `dq-frame-and-current-loop`
- **Worked example:** The permanent-magnet machine of the course drive at 30 N m and 3000 rpm with no d-axis current: −209 V and 385 V on the two axes, 438.6 V in all, inside the 461.9 V of the inverter.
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
- **Worked example:** The permanent-magnet machine of the course drive: proportional gains of 12.6 Ω and 31.6 Ω for the two axes at 502.5 Hz, a speed loop at 50.25 Hz, and the start to 3000 rpm under the current limit.
- **Interactive figure:** Speed at which a torque step arrives, seven steps from 0 to 3000 rpm: the two currents without decoupling, where the disturbance grows with speed.
- **Batch:** 4

### 15. `mtpa-and-field-weakening`

- **Title:** More torque per ampere, more speed per volt: MTPA and field weakening · 最大转矩电流比与弱磁控制
- **Module:** `md.foc`
- **In one line:** Choose the dq current references for the most torque per ampere and for speeds above base speed.
- **The reader can:**
  1. draw the current limit and the voltage limit in the plane of the two currents and say how the voltage limit shrinks with speed
  2. find the current angle of most torque per ampere and what it gains over a current on the q axis alone
  3. find the base speed and the current references above it, and where the range ends
  4. state the risk at high speed: the back-EMF against the DC link if the inverter stops switching
- **Prerequisites:** `field-oriented-control-of-pmsm`
- **Worked example:** The permanent-magnet machine of the course drive at 12 A: 30.55 N m on the q axis alone, 32.11 N m at −4.83 A and 16.27 A; base speed 3213 rpm, the end of the range at 4750 rpm.
- **Interactive figure:** Speed, twelve steps from 2000 rpm to 4750 rpm: the voltage limit closing over the current limit and the operating point moving along it.
- **Batch:** 4

### 16. `field-oriented-control-of-induction-machines`

- **Title:** Field-oriented control of the induction machine · 感应电机的磁场定向控制
- **Module:** `md.foc`
- **In one line:** Explain rotor-flux orientation and the slip relation of indirect field-oriented control.
- **The reader can:**
  1. explain orientation on the rotor flux: one current sets the flux slowly, the other the torque at once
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
| slip | 转差率 |
| breakdown torque | 最大转矩 |
| no-load test, locked-rotor test | 空载试验、堵转试验 |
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
| rotor-flux orientation | 转子磁场定向 |
| permanent-magnet synchronous machine | 永磁同步电机 |
| induction machine | 感应电机 |
| nameplate | 铭牌 |
