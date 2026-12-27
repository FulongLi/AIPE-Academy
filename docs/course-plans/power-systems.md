# Power Systems: course plan

This is the plan the writer of Power Systems works from. It was made before any of its lessons was written and it stays
after they are: a lesson's block says what was intended, the lesson says what was done. `curriculum/map.json` holds
the same lessons in the same order, and `tests/test_course_plans.py` holds the two together: slug, module, title,
one-line objective and prerequisites of a planned entry are those of its block here, and a written lesson keeps the
module, the titles and the prerequisites its block names. How three writers work side by side, which files each owns
and what was learned from the first course is in [README.md](README.md).

Scope and order follow what university courses in the subject commonly cover, as judged for this repository. No
textbook was opened, quoted or followed for it, and every figure of the lessons is to be an original drawing.

## Scope and order

Twenty lessons in fifteen modules, in the order of the map, after the reference lesson on three-phase systems that the subject already has. The course goes from the network in per unit, through cables, transformers and the generator, to power flow, faults and protection; then stability and frequency control; then the converter in the grid, which is where this project's own work lies: the grid-following converter and its PLL, grid codes and fault ride-through, weak grids, grid-forming control, converter-dominated systems, DC networks and microgrids. The module on solid-state transformers keeps its three articles of the AIPE website and gets no lesson.

No module was merged or dropped: each of the fifteen holds at least one lesson or article, and the module ids stay as they are. Against the earlier list (`docs/roadmap.md` says why for each): the reference lesson already teaches the per-unit system, so the first lesson applies it to a whole network and does not teach it again; bus types are taught with the power-flow problem and not in a lesson of their own; the linear (DC) power flow is a transmission method that fails in a network whose cables have more resistance than reactance, as this one's do; and small-signal stability of machines gave way to voltage stability, which the weak-grid lesson builds on. Voltage and reactive-power control has no lesson of its own: taps are in the transformer lesson, excitation in the generator lesson, compensation in the voltage-stability lesson and the converter's part in the grid-code lesson.

## Taught elsewhere, and not again here

- **Three-phase quantities and the per-unit system** (bases, change of base, why the ideal transformer vanishes): `three-phase-fundamentals`, the reference lesson of this subject (thirteen-section form, English only). It stays as it is: a side entrance of the reading order that leads into the course, as the buck reference lesson does in Power Electronics. The first lesson here applies its rules to the whole course network and teaches none of them again.
- **Phasors and complex power:** `phasors-impedance-and-ac-power`, `complex-numbers-for-ac-circuits` (Foundations).
- **The transformer as a circuit** (ideal transformer, magnetising and leakage inductance): `transformer-design-for-converters` (Power Electronics). The transformer lesson here places it in the network; its tests, losses and regulation are `transformer-tests-losses-and-regulation` (Machines and Drives).
- **The dq frame and the current loop of the inverter:** `dq-frame-and-current-loop`. The grid-following lesson adds the PLL and the references; it does not teach the loop again.
- **Where the EMF and the reactance of a synchronous machine come from:** `synchronous-machine-field-and-reluctance-torque` (Machines and Drives). The generator lesson here takes the machine as a voltage behind a reactance and derives the phasor diagram and the power angle, once, for both subjects.
- **Sharing a load by droop** is computed once for each pair: one unit and its deviation in `frequency-control-and-droop`, the converter alone in `grid-forming-converters`, generator set and converter together in `microgrid-structure-and-droop-control`.
- **Feedback, margins and the impedance view of two connected systems:** `feedback-loop-gain-and-stability-margins`, `input-filter-design-and-loop-interaction`.
- **Voltage rise from generation on a feeder and hosting capacity:** `hosting-capacity-and-voltage-rise` (Renewable Energy), which uses the feeder of this course.

## The running design: the course network

One small low-voltage network behind an 11 kV connection: four buses, one transformer, two cables, one load, a generator set and the three-phase inverter of the power-electronics course as the converter-interfaced source. Every lesson computes with it, on one base of 100 kVA. `labs/power-systems/network_design.py` holds every number once; its head has the single-line sketch. In a power flow bus 1 is the slack bus. In the base case the generator set is off and bus 3 sits just inside the voltage band, which gives the tap changer and the power factor of the load something to do. The converter is small against this network (a short-circuit ratio of 123 at bus 4): its reactive power moves its bus by a quarter of a per cent. The lessons on the converter in the grid therefore also compute with the weak connection of the design, the converter behind a pure reactance for a short-circuit ratio from 20 down to 1.5. The design also holds the two other cases the lessons use: the generator set on, holding the voltage of bus 2, and the island.

`python labs/power-systems/network_design.py` prints the design; this is its output, and a test keeps it so:

```text
Base                          100 kVA; 11 kV and 400 V; 50 Hz
Base impedance                1210 Ohm at 11 kV, 1.60 Ohm at 400 V
Base current                  5.249 A at 11 kV, 144.34 A at 400 V
Grid behind bus 1             fault level 20 MVA, reactance 0.0050 pu
Transformer T1                100 kVA, 11 kV / 400 V, Dyn11, 4 % impedance: 0.0100 + j0.0387 pu
T1 losses                     200 W no load, 1000 W at rated current; no-load current 1.5 %
T1 taps                       5 positions of 2.5 % on the 11 kV winding
Cable                         0.32 + j0.08 Ohm/km, 0.30 uF/km, 200 A; zero sequence 4 times positive sequence
Cable A, bus 2 to 3           400 m: 0.128 + j0.032 Ohm = 0.0800 + j0.0200 pu
Cable B, bus 2 to 4           200 m: 0.064 + j0.016 Ohm = 0.0400 + j0.0100 pu
Load at bus 3                 40 kW at power factor 0.9 lagging: 0.400 + j0.1937 pu, 64.2 A
Converter at bus 4            10 kW (0.1 pu), rating 11.11 kVA, 16.04 A; into a fault 1.2 times that: 19.2 A
Generator set G at bus 2      60 kVA, 48 kW; x_d 1.80, x_d' 0.25, x_d'' 0.15 pu on its rating
G on the common base          x_d 3.000, x_d' 0.4167, x_d'' 0.250 pu
G dynamics                    inertia constant 1.0 s on its rating; droop 4 %, governor lag 0.5 s; converter droop 4 %, virtual inertia 2 s
Case: generator on            G delivers 30 kW and holds bus 2 at 1.0 pu
Case: island                  G carries 30 kW alone; load step 10 kW
Case: converter alone         the converter forms an island with 5 kW of load; load step 3 kW
Converter in a dip            below 0.9 pu: 2 pu of reactive current per pu of missing voltage, within 1.2 pu in all
Converter, voltage support    no reactive power within 2 % of nominal, all of it at 5 %
Converter, PLL                second-order loop, natural frequency 20 Hz (taken as its bandwidth), damping ratio 0.707
Three-phase fault at bus 2    0.0100 + j0.0437 pu; 2.229 MVA, 3.22 kA from the grid
Three-phase fault at bus 3    0.0900 + j0.0637 pu; 0.907 MVA, 1.31 kA from the grid
Three-phase fault at bus 4    0.0500 + j0.0537 pu; 1.362 MVA, 1.97 kA from the grid
Short-circuit ratio at bus 4  123 for the one converter
Weak connection               pure reactance for a ratio of 20, 10, 5, 3, 2, 1.5: 0.72 to 9.6 Ohm on the converter's base of 14.4 Ohm
Voltage band                  5 % either side of nominal
Relay law                     t = TMS * A / (M ** B - 1), M = current / pick-up current; A = 10 s, B = 1; grading margin 0.3 s
Relay pick-up                 100 A on cable A, 180 A on the incomer of bus 2; the relay of cable A set to 0.3 s for a three-phase fault at bus 3
DC variant of feeder B        800 V between the poles; droop 5 % of that at rated current
DC variant, two sources       each 10 kW (12.5 A), behind 200 m and 400 m of the same cable: 2 conductors of 0.32 Ohm/km in the loop, 0.128 and 0.256 Ohm
```

**Rules for the labs.** A lab of this subject imports `network_design` and takes every parameter of the network from it; it restates none. A lesson that needs a variation (a longer cable, a weaker grid, the island) makes it an argument of its lab with the course network as the default, and says in its text what was varied. A parameter that a lesson needs and the design does not hold is asked for and added to the design, not to a lab. The voltage band, the relay law and its pick-up currents, the converter's fault current and its reactive current in a dip are assumed and are said to be assumed wherever they are used; a grid code or a relay standard is described in words and none of its numbers is reproduced. Nothing is a measurement.

## Lessons

Each lesson is a picture-first lesson in English and Chinese (`templates/lesson-template-visual.md`, `docs/curriculum-guide.md`). The worked example and the interactive figure named here are the ones the lesson carries; the numbers quoted are what the running design gives, and the lab of the lesson computes them again.

### 1. `per-unit-network-and-single-line-diagram`

- **Title:** The network in per unit: from single-line diagram to impedance diagram · 标幺制下的电网：从单线图到阻抗图
- **Module:** `ps.per-unit`
- **In one line:** Turn the single-line diagram of a network with two voltage levels into one per-unit impedance diagram.
- **The reader can:**
  1. read a single-line diagram: buses, transformer, cables, load, generator, converter and breakers
  2. bring every element of a network, each given in ohms or on its own rating, to one common base with the rule of the reference lesson
  3. draw the per-unit impedance diagram and find the impedance between the source and a bus
  4. say what a tap away from the nominal ratio leaves in the diagram
- **Prerequisites:** `three-phase-fundamentals`
- **Worked example:** The course network on 100 kVA: cable A of 0.128 + j0.032 Ω becomes 0.08 + j0.02 pu, the generator's 0.25 pu on 60 kVA becomes 0.417 pu, the grid of 20 MVA becomes 0.005 pu; from the grid to bus 3 there are 0.09 + j0.0637 pu.
- **Interactive figure:** Fault level of the grid behind bus 1, seven steps from 5 MVA to 100 MVA: the shares of grid, transformer and cable in the impedance from the source to bus 3.
- **Batch:** 1

### 2. `lines-and-cables`

- **Title:** Lines and cables: resistance, reactance and voltage drop · 线路与电缆：电阻、电抗与电压降落
- **Module:** `ps.components`
- **In one line:** Find the voltage drop and the loss of a feeder from the power it carries.
- **The reader can:**
  1. compute the series impedance and the charging power of a cable from its data per kilometre, and decide when the capacitance may be left out
  2. find the voltage drop and the loss of a feeder from P and Q with the short-line model, from the phasor diagram and from the approximation r p + x q
  3. explain why the ratio of resistance to reactance decides whether active or reactive power moves the voltage
  4. check a feeder against its current rating and against a voltage band
- **Prerequisites:** `per-unit-network-and-single-line-diagram`
- **Worked example:** Cable A of the course network carrying the 40 kW load at nominal voltage: 0.08 + j0.02 pu, a drop of about 3.6 %, a loss of about 1.6 kW, and 6 var of charging that may be left out.
- **Interactive figure:** Length of the cable, twelve steps from 100 m to 1200 m: the phasor diagram of the two ends, the voltage at the far end against the band and the loss.
- **Batch:** 1

### 3. `three-phase-transformer-connections`

- **Title:** Transformers in the network: connections, vector groups and taps · 电网中的变压器：联结方式、联结组别与分接头
- **Module:** `ps.transformers`
- **In one line:** Predict the ratio and the phase shift of a three-phase transformer, place it in the network and choose a tap.
- **The reader can:**
  1. predict the ratio and the phase shift of star and delta connections and read a vector group such as Dyn11
  2. place a transformer in the per-unit network as r + jx and read what voltage it costs at a load
  3. say which connections let zero-sequence current pass and what an earthed star point does
  4. choose a tap position that brings a busbar back into the voltage band
- **Prerequisites:** `lines-and-cables`, `transformer-design-for-converters`
- **Worked example:** T1 of the course network at the base case: Dyn11, the low voltage 30° ahead; 0.01 + j0.0387 pu, a drop of about 1.1 %; one tap step of 2.5 % on the 11 kV winding and what it does to bus 2 and bus 3.
- **Interactive figure:** Tap position, the five positions of T1: the voltages of bus 2 and bus 3 against the band.
- **Batch:** 1

### 4. `synchronous-generator-in-the-network`

- **Title:** The synchronous generator in the network: a voltage behind a reactance · 电网中的同步发电机：电抗后的电动势
- **Module:** `ps.machines`
- **In one line:** Find the power angle, the excitation and the reactive power of a generator from its model as a voltage behind a reactance.
- **The reader can:**
  1. represent a round-rotor generator as an EMF behind its synchronous reactance and draw its phasor diagram at a given P and Q
  2. derive the power-angle relation from that diagram and say what the prime mover and the excitation each control
  3. sketch the operating limits in the P-Q plane: stator current, field current, prime mover and steady-state stability
  4. say which reactance stands for the machine in a fault study, a stability study and a steady-state study, and what the inertia constant measures
- **Prerequisites:** `per-unit-network-and-single-line-diagram`, `phasors-impedance-and-ac-power`
- **Worked example:** The generator set G of the course network at 48 kW and power factor 0.8 lagging on bus 2: EMF 2.53 pu at a power angle of 34.7°, and the largest power that excitation can carry.
- **Interactive figure:** Excitation, eight values of the EMF at a constant 48 kW: the phasor diagram turns from absorbing to supplying reactive power while the power angle shrinks.
- **Batch:** 1

### 5. `power-flow-problem-and-bus-admittance`

- **Title:** The power-flow problem and the bus admittance matrix · 潮流问题与节点导纳矩阵
- **Module:** `ps.power-flow`
- **In one line:** Build the bus admittance matrix of a small network and write the power-flow equations.
- **The reader can:**
  1. build the bus admittance matrix of a small network from its branches
  2. classify the buses as slack, PV and PQ and count unknowns against equations
  3. write the power balance of a bus and explain why the equations are not linear
  4. solve a small case by repeated substitution and watch it converge
- **Prerequisites:** `lines-and-cables`, `three-phase-transformer-connections`, `vectors-matrices-and-state-space`
- **Worked example:** The four-bus course network: the admittances of T1 and of the two cables, the 4 × 4 matrix, and two rounds of substitution for the voltage of bus 3.
- **Interactive figure:** Number of iterations, from 0 to 10: the bus voltages of the course network approaching their solution.
- **Batch:** 2

### 6. `newton-raphson-power-flow`

- **Title:** Newton-Raphson power flow: voltages, flows and losses · 牛顿-拉夫逊潮流：电压、潮流与损耗
- **Module:** `ps.power-flow`
- **In one line:** Solve the course network in Python and interpret voltages, flows and losses.
- **The reader can:**
  1. explain one Newton step: mismatch, Jacobian matrix, correction
  2. solve the four-bus network with the lab and read bus voltages, branch flows and losses
  3. check a solution by the power balance of every bus and of the whole network
  4. predict how a tap, the converter's injection or a generator holding its voltage moves the result, and confirm it by solving again
- **Prerequisites:** `power-flow-problem-and-bus-admittance`, `synchronous-generator-in-the-network`, `python-for-engineering-calculations`
- **Worked example:** The base case of the course network with bus 1 as the slack bus: bus 3 at about 0.951 pu, just inside the band of 5 %; the grid supplies about 31.9 kW and 20.4 kvar, of which about 1.9 kW is lost. With the generator set on, bus 2 holds its voltage.
- **Interactive figure:** Load at bus 3, twelve steps from 5 kW to 60 kW: the voltages of the four buses against the band and the loss of the network.
- **Batch:** 2

### 7. `symmetrical-fault-currents`

- **Title:** Three-phase faults and the short-circuit level · 三相短路与短路容量
- **Module:** `ps.faults`
- **In one line:** Compute the three-phase fault current and the short-circuit level at a bus from a Thévenin equivalent.
- **The reader can:**
  1. reduce the network seen from a fault to one source behind one impedance and compute the fault current
  2. state the strength of a bus as a short-circuit power and convert between that power, the current and the per-unit impedance
  3. add what a generator contributes through its subtransient reactance, and explain why a converter adds little more than its rated current
  4. sketch the fault current over time: the decaying offset and what sets its time constant
- **Prerequisites:** `lines-and-cables`, `three-phase-transformer-connections`, `synchronous-generator-in-the-network`, `capacitors-inductors-and-rc-rl-transients`
- **Worked example:** Faults at buses 2, 3 and 4 of the course network: 3.22 kA, 1.31 kA and 1.97 kA from the grid; at bus 2 the generator set adds 577 A and the converter 19 A.
- **Interactive figure:** Place of the fault along cable A, nine steps from bus 2 to bus 3: the fault current and the voltage that remains at bus 2.
- **Batch:** 2

### 8. `symmetrical-components`

- **Title:** Symmetrical components: three balanced sets for one unbalanced one · 对称分量法：把一组不对称量分解为三组对称量
- **Module:** `ps.faults`
- **In one line:** Decompose an unbalanced set into positive, negative and zero sequence and draw the sequence networks.
- **The reader can:**
  1. decompose three unbalanced phasors into positive-, negative- and zero-sequence sets and put them together again
  2. explain why a symmetrical network splits into three independent sequence networks
  3. draw the three sequence networks of the course network and say how the transformer connection and the earthing shape the zero-sequence one
  4. compute the unbalance of a set of voltages or currents
- **Prerequisites:** `three-phase-transformer-connections`, `complex-numbers-for-ac-circuits`
- **Worked example:** A single-phase load of 64.2 A on phase a alone: each sequence current is 21.4 A; the zero-sequence network of the course network stops at the delta winding of T1.
- **Interactive figure:** Current of phase a against the other two, nine steps from 0 to 2 times: the three sequence sets redrawn.
- **Batch:** 2

### 9. `unbalanced-faults`

- **Title:** Unbalanced faults: one phase to earth, two phases, two phases to earth · 不对称故障：单相接地、两相短路与两相接地
- **Module:** `ps.faults`
- **In one line:** Compute the currents of the unbalanced faults from the connected sequence networks.
- **The reader can:**
  1. connect the sequence networks for each kind of fault and compute the fault currents
  2. compare the earth-fault current with the three-phase fault current and say what the earthing does to it
  3. find the voltages of the healthy phases during a fault
  4. say what a converter feeds into an unbalanced fault and why its negative-sequence behaviour matters
- **Prerequisites:** `symmetrical-components`, `symmetrical-fault-currents`
- **Worked example:** Faults at bus 3 of the course network: about 0.76 kA for one phase to earth and 1.13 kA between two phases, against 1.31 kA for the three-phase fault.
- **Interactive figure:** Zero-sequence impedance of the cable, six steps from 1 to 6 times its positive-sequence impedance: the earth-fault current against the three-phase fault current, and the voltages of the healthy phases.
- **Batch:** 2

### 10. `overcurrent-protection-and-coordination`

- **Title:** Overcurrent protection: seeing a fault and clearing it in order · 过电流保护：发现故障并按顺序切除
- **Module:** `ps.protection`
- **In one line:** Set and grade two overcurrent relays on a radial feeder.
- **The reader can:**
  1. state what protection has to do and name its parts: instrument transformer, relay, breaker, fuse
  2. choose a pick-up current between the largest load current and the smallest fault current
  3. grade two inverse-time relays in series with a time margin and read their curves
  4. explain why a fault fed by converters can stay below the pick-up current, and name what is used instead
- **Prerequisites:** `symmetrical-fault-currents`, `unbalanced-faults`
- **Worked example:** The relay of cable A (pick-up 100 A), set to 0.3 s for a fault at bus 3 (time setting 0.363), and the relay of the incomer of bus 2 (180 A) with the assumed relay law. Graded 0.3 s apart at the bus-3 fault (0.376), the two are only 0.107 s apart at the 3.22 kA of a fault at bus 2, the largest current both relays see, because with this law the margin shrinks as the current grows; so the incomer is graded there (0.703). The 19 A of the converter in the island, which neither relay sees.
- **Interactive figure:** Fault current, ten steps from 150 A to 3.2 kA on a logarithmic scale: the operating times of the two relays and the margin between them.
- **Batch:** 2

### 11. `swing-equation-and-equal-area-criterion`

- **Title:** The swing equation and the equal-area criterion · 摇摆方程与等面积定则
- **Module:** `ps.stability`
- **In one line:** Find the critical clearing angle and time of one machine against a stiff grid.
- **The reader can:**
  1. write the swing equation of one machine against a stiff grid and say what each term stands for
  2. find the steady power angle and the frequency of small swings about it
  3. find the critical clearing angle of a fault with the equal-area criterion, and the clearing time that belongs to it
  4. simulate the swing step by step and compare it with the criterion
- **Prerequisites:** `synchronous-generator-in-the-network`, `numerical-integration-of-circuit-equations`
- **Worked example:** The generator set G against the grid through T1, delivering 48 kW, with a three-phase fault at bus 2: a power angle near 11° before the fault, a critical angle near 117° and a critical clearing time near 0.17 s.
- **Interactive figure:** Clearing time, eleven steps from 0.05 s to 0.30 s: the power angle against time and the two areas, stable up to the critical time.
- **Batch:** 3

### 12. `voltage-stability-and-the-pv-curve`

- **Title:** Voltage stability: how much power a feeder can deliver · 电压稳定：一条馈线能输送多少功率
- **Module:** `ps.stability`
- **In one line:** Draw the curve of voltage against delivered power and find its limit.
- **The reader can:**
  1. derive the voltage at the end of a feeder as a function of the power delivered and draw the curve
  2. find the largest power a feeder can deliver at a given power factor and the voltage at which it does
  3. explain what reactive support (a capacitor bank, the excitation of a generator, a converter) does to that limit, and what a constant-power load does beyond it
  4. relate the limit to the short-circuit power of the bus
- **Prerequisites:** `newton-raphson-power-flow`, `symmetrical-fault-currents`
- **Worked example:** Bus 3 of the course network behind 0.09 + j0.0637 pu: at power factor 0.9 lagging the limit is about 205 kW at a voltage near 0.50 pu. That is five times the load and far more than the cable and T1 may carry: here the current rating and the voltage band bind first, and the lesson says so.
- **Interactive figure:** Power factor of the load, eight steps from 0.8 lagging to 0.95 leading: the curve of voltage against power and its nose.
- **Batch:** 3

### 13. `frequency-control-and-droop`

- **Title:** Frequency control: inertia, droop and bringing the frequency back · 频率控制：惯量、下垂与频率恢复
- **Module:** `ps.grid-control`
- **In one line:** Compute the first rate of change of frequency and the steady deviation after a load step, and say how units share it.
- **The reader can:**
  1. explain why frequency shows the balance of generation and load, and compute the first rate of change of frequency from the inertia
  2. compute the steady frequency deviation from the droop, and say how two units with droop share a step
  3. tell primary, secondary and tertiary control apart by what each does and how fast
  4. simulate a load step with inertia, droop and a governor lag
- **Prerequisites:** `swing-equation-and-equal-area-criterion`, `feedback-loop-gain-and-stability-margins`
- **Worked example:** The generator set G alone on the island of the course network, carrying 30 kW: a step of 10 kW gives 4.2 Hz/s at first and settles 0.42 Hz low with a droop of 4 % and a governor lag of 0.5 s.
- **Interactive figure:** Inertia constant, eight steps from 0.5 s to 6 s: the frequency after the same load step, its first slope and its lowest point.
- **Batch:** 3

### 14. `grid-following-converter-and-pll`

- **Title:** The grid-following converter and its PLL · 跟网型变换器及其锁相环
- **Module:** `ps.grid-converters`
- **In one line:** Explain how a PLL-synchronised current-controlled converter injects active and reactive power.
- **The reader can:**
  1. explain how a phase-locked loop finds the grid angle by driving the q-axis voltage to zero, and tune it for a bandwidth
  2. set the d- and q-axis current references for a wanted P and Q and state the limit the current rating sets
  3. follow a phase jump of the grid through the loop and say what the converter injects meanwhile
  4. say why this converter needs a grid that others form
- **Prerequisites:** `dq-frame-and-current-loop`, `feedback-loop-gain-and-stability-margins`
- **Worked example:** The inverter of the course at bus 4: a d-axis voltage of 326.6 V, 20.4 A on the d axis for 10 kW, the q-axis current its 11.1 kVA leaves for reactive power, and the gains of its 20 Hz PLL.
- **Interactive figure:** Bandwidth of the PLL, eight steps from 5 Hz to 100 Hz: the estimated angle after a phase jump of 20°.
- **Batch:** 3

### 15. `grid-codes-and-fault-ride-through`

- **Title:** Grid codes, reactive support and fault ride-through · 并网导则、无功支撑与故障穿越
- **Module:** `ps.grid-converters`
- **In one line:** State what a grid code asks of a converter in normal operation and during faults.
- **The reader can:**
  1. state the kinds of requirement a grid code makes: ranges of voltage and frequency, reactive capability, behaviour in a dip, power quality; and why each is made, without the numbers of any one code
  2. compute the voltage dip at the converter for a fault elsewhere in the network, and the reactive current the converter can add within its limit
  3. apply a characteristic of reactive power against voltage and find what it does to the bus voltage, in a strong and in a weak connection
  4. explain riding through a fault: stay connected, limit the current, support the voltage, return to power
- **Prerequisites:** `grid-following-converter-and-pll`, `symmetrical-fault-currents`
- **Worked example:** A three-phase fault at bus 3 of the course network leaves about 0.75 pu at bus 2 and bus 4, where the assumed characteristic asks for 0.5 pu of reactive current. In normal operation, at nominal voltage, the rating leaves the converter 4.84 kvar beside its 10 kW. To first order (reactance times reactive power) that moves bus 4 by 0.26 %; on the weak connection with a ratio of 5 it moves the voltage by 8.7 %.
- **Interactive figure:** Voltage that remains during the dip, eleven steps from 0 to 1 pu: the active and the reactive current of the converter under the assumed characteristic, inside its current limit.
- **Batch:** 3

### 16. `weak-grids-and-short-circuit-ratio`

- **Title:** Weak grids and the short-circuit ratio · 弱电网与短路比
- **Module:** `ps.grid-converters`
- **In one line:** Relate grid impedance and short-circuit ratio to the stability of a grid-following converter.
- **The reader can:**
  1. compute the short-circuit ratio of a connection and turn it into a grid impedance on the converter's own base
  2. show how the voltage at the connection point answers the converter's own P and Q as the ratio falls, and find the power limit
  3. explain how the grid impedance enters the loop of the PLL and why a fast PLL on a weak grid loses stability
  4. name the remedies: a slower PLL, voltage support, grid-forming control
- **Prerequisites:** `grid-codes-and-fault-ride-through`, `voltage-stability-and-the-pv-curve`
- **Worked example:** Bus 4 of the course network has a short-circuit ratio of 123 for the one converter. On the weak connection of the design the limit of power at unity power factor is half the ratio: 1.5, 1.0 and 0.75 times the rating at ratios of 3, 2 and 1.5.
- **Interactive figure:** Short-circuit ratio, the six values of the weak connection from 20 down to 1.5: the voltage at the connection point against injected power, with its limit.
- **Batch:** 4

### 17. `grid-forming-converters`

- **Title:** Grid-forming converters: droop and virtual inertia · 构网型变换器：下垂与虚拟惯量
- **Module:** `ps.grid-converters`
- **In one line:** Contrast grid-forming with grid-following control and explain droop and virtual inertia.
- **The reader can:**
  1. contrast a converter that behaves as a voltage source with one that behaves as a current source, at a load step and at a fault
  2. derive the droop of frequency against power from the power-angle relation
  3. add virtual inertia and compute the first rate of change of frequency and the lowest point after a step
  4. state the limit: what the converter does when its current limit is reached
- **Prerequisites:** `weak-grids-and-short-circuit-ratio`, `frequency-control-and-droop`
- **Worked example:** The inverter of the course alone, forming an island with 5 kW of load: a step of 3 kW settles 0.6 Hz low with a droop of 4 %, and falls at first at 3.4 Hz/s with a virtual inertia constant of 2 s.
- **Interactive figure:** Virtual inertia constant, seven steps from 0 to 5 s: the frequency of the island after the load step.
- **Batch:** 4

### 18. `low-inertia-systems`

- **Title:** Converter-dominated grids: less inertia, less fault current · 变换器主导的电网：惯量更小，短路电流更小
- **Module:** `ps.converter-dominated`
- **In one line:** Explain how replacing synchronous machines with converters changes frequency dynamics and fault currents.
- **The reader can:**
  1. compute how the inertia and the fault level of a system fall as converters take the place of machines
  2. predict the first rate of change of frequency and the lowest point at a given share of converters, and say when a fast response is needed
  3. explain, with the impedance view of the input-filter lesson, how a converter and the grid impedance can oscillate against each other
  4. list what grid-forming converters, synchronous condensers and fast reserves each give back
- **Prerequisites:** `grid-forming-converters`, `input-filter-design-and-loop-interaction`
- **Worked example:** The island of the course network as the share of converter rating grows from none to nine tenths: the inertia constant, the first rate of change of frequency after a 10 kW step, and the fault current at bus 2.
- **Interactive figure:** Share of generation behind converters, ten steps from 0 to 90 %: inertia, first rate of change of frequency after the same step, and fault current.
- **Batch:** 4

### 19. `hvdc-and-dc-distribution`

- **Title:** DC networks: from the DC link to HVDC · 直流网络：从直流母线到高压直流输电
- **Module:** `ps.dc-grids`
- **In one line:** Compare AC and DC transfer of the same power and explain voltage control in a DC network.
- **The reader can:**
  1. compare the transfer of the same power over the same conductors with AC and with DC: current, loss and voltage drop, and say which limits of AC have no counterpart
  2. describe a DC link between two AC networks by what each of its two converter stations controls
  3. share a load between two sources on a DC bus by voltage droop and find what the cable resistance does to the sharing
  4. name what is harder with DC: breaking a fault current
- **Prerequisites:** `lines-and-cables`, `grid-following-converter-and-pll`, `multilevel-inverters`
- **Worked example:** 10 kW over the 200 m of cable B: 40 W lost with three-phase AC at 400 V, 20 W with DC at 800 V; two sources with a droop of 5 % sharing that load on the 800 V bus.
- **Interactive figure:** Droop, eight steps from 1 % to 10 %: the sharing error of two sources behind unequal cables, and the bus voltage.
- **Batch:** 4

### 20. `microgrid-structure-and-droop-control`

- **Title:** Microgrids: islanding, sharing and coming back · 微电网：孤岛运行、功率分担与重新并网
- **Module:** `ps.microgrids`
- **In one line:** Describe a microgrid and share its load between a generator set and a converter by droop.
- **The reader can:**
  1. describe AC, DC and hybrid microgrids and the roles in them: forming the grid, feeding it, storing, consuming
  2. compute how a generator set and a converter share active power by frequency droop, and say why sharing reactive power is poor in a resistive low-voltage network
  3. walk through islanding and through coming back: what is detected, what is shed, and what must agree before the breaker closes
  4. say what secondary control restores
- **Prerequisites:** `grid-forming-converters`, `newton-raphson-power-flow`
- **Worked example:** The course network islanded at bus 1: the generator set and the converter, both with 4 % droop, share the 40 kW of the load as their ratings are, 48 to 10: 33.1 kW and 6.9 kW, each with its part of the cable losses on top, near 48.6 Hz.
- **Interactive figure:** Droop of the converter, eight steps from 1 % to 8 %: the share of the load each source takes and the frequency of the island.
- **Batch:** 4

## Batches

One pull request per batch, in this order; a batch is merged when the lessons it needs from another new subject are on main.

| Batch | Lessons | Needs on main from another new subject |
| --- | --- | --- |
| 1 | `per-unit-network-and-single-line-diagram`, `lines-and-cables`, `three-phase-transformer-connections`, `synchronous-generator-in-the-network` | nothing |
| 2 | `power-flow-problem-and-bus-admittance`, `newton-raphson-power-flow`, `symmetrical-fault-currents`, `symmetrical-components`, `unbalanced-faults`, `overcurrent-protection-and-coordination` | nothing |
| 3 | `swing-equation-and-equal-area-criterion`, `voltage-stability-and-the-pv-curve`, `frequency-control-and-droop`, `grid-following-converter-and-pll`, `grid-codes-and-fault-ride-through` | nothing |
| 4 | `weak-grids-and-short-circuit-ratio`, `grid-forming-converters`, `low-inertia-systems`, `hvdc-and-dc-distribution`, `microgrid-structure-and-droop-control` | nothing |

## Terms

The Chinese edition uses these words for these terms, in every lesson and every figure of the subject.

| English | Chinese |
| --- | --- |
| per-unit system; per-unit value | 标幺制；标幺值 |
| base (power, voltage, impedance) | 基准值（基准功率、基准电压、基准阻抗） |
| single-line diagram | 单线图 |
| converter | 变换器 |
| bus, busbar | 母线 |
| feeder | 馈线 |
| voltage drop (of the phasors); voltage loss (of the magnitudes) | 电压降落；电压损耗 |
| voltage band | 电压允许范围 |
| short-circuit level, short-circuit power | 短路容量 |
| fault current | 短路电流 |
| vector group | 联结组别 |
| tap, tap changer | 分接头、分接开关 |
| positive, negative, zero sequence | 正序、负序、零序 |
| sequence network | 序网络 |
| power flow | 潮流 |
| bus admittance matrix | 节点导纳矩阵 |
| slack bus, PV bus, PQ bus | 平衡节点、PV 节点、PQ 节点 |
| power angle | 功角 |
| synchronous reactance | 同步电抗 |
| transient, subtransient reactance | 暂态电抗、次暂态电抗 |
| inertia constant H (the inertia time constant 惯性时间常数 is twice H) | 惯性常数 |
| swing equation | 摇摆方程 |
| equal-area criterion | 等面积定则 |
| critical clearing time | 极限切除时间 |
| droop; droop coefficient | 下垂；调差系数 |
| primary, secondary frequency control | 一次调频、二次调频 |
| rate of change of frequency | 频率变化率 |
| grid-following | 跟网型 |
| grid-forming | 构网型 |
| phase-locked loop (PLL) | 锁相环（PLL） |
| short-circuit ratio | 短路比 |
| weak grid | 弱电网 |
| fault ride-through | 故障穿越 |
| grid code | 并网导则 |
| virtual inertia | 虚拟惯量 |
| microgrid | 微电网 |
| islanding, island | 孤岛运行、孤岛 |
| relay | 继电器 |
| pick-up current | 动作电流 |
| grading margin | 时间级差 |
| circuit breaker | 断路器 |
| generator set | 发电机组 |
| converter station (of a DC link) | 换流站 |
