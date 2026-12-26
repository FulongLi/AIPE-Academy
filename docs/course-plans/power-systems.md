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

Twenty lessons in fifteen modules, in the order of the map, after the reference lesson on three-phase systems that the subject already has. The course goes from per-unit, through cables, transformers and the generator, to power flow, faults and protection; then stability and frequency control; then the converter in the grid, which is where this project's own work lies: the grid-following converter and its PLL, grid codes and fault ride-through, weak grids, grid-forming control, converter-dominated systems, DC networks and microgrids. The module on solid-state transformers keeps its three articles of the AIPE website and gets no lesson.

No module was merged or dropped: each of the fifteen holds at least one lesson or article, and the module ids stay as they are. Three lessons of the earlier list were not taken up (`docs/roadmap.md` says why): bus types are taught with the power-flow problem and not in a lesson of their own; the linear (DC) power flow is a transmission method that fails in a network whose cables have more resistance than reactance, as this one's do; and small-signal stability of machines gave way to voltage stability, which the weak-grid lesson builds on.

## Taught elsewhere, and not again here

- **Three-phase quantities, and a first look at per unit:** `three-phase-fundamentals`, the reference lesson of this subject (thirteen-section form, English only). It stays as it is: a side entrance of the reading order that leads into the course, as the buck reference lesson does in Power Electronics. `per-unit-system` takes the per-unit idea it introduces to a network with two voltage levels and a change of base.
- **Phasors and complex power:** `phasors-impedance-and-ac-power`, `complex-numbers-for-ac-circuits` (Foundations).
- **The transformer as a circuit** (ideal transformer, magnetising and leakage inductance): `transformer-design-for-converters` (Power Electronics). The transformer lesson here places it in the network; its tests, losses and regulation are `transformer-tests-losses-and-regulation` (Machines and Drives).
- **The dq frame and the current loop of the inverter:** `dq-frame-and-current-loop`. The grid-following lesson adds the PLL and the references; it does not teach the loop again.
- **Where the EMF and the reactance of a synchronous machine come from:** `synchronous-machine-field-and-reluctance-torque` (Machines and Drives). The generator lesson here takes the machine as a voltage behind a reactance and derives the phasor diagram and the power angle, once, for both subjects.
- **Feedback, margins and the impedance view of two connected systems:** `feedback-loop-gain-and-stability-margins`, `input-filter-design-and-loop-interaction`.
- **Voltage rise from generation on a feeder and hosting capacity:** `hosting-capacity-and-voltage-rise` (Renewable Energy), which uses the feeder of this course.

## The running design: the course network

One small low-voltage network behind an 11 kV connection: four buses, one transformer, two cables, one load, a generator set and the three-phase inverter of the power-electronics course as the converter-interfaced source. Every lesson computes with it, on one base of 100 kVA. `labs/power-systems/network_design.py` holds every number once; its head has the single-line sketch. In the base case the generator set is off and bus 3 sits just inside the voltage band, which is what makes taps, reactive power and the converter worth a lesson each.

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
G dynamics                    inertia constant 1.0 s on its rating; droop 4 %; converter droop 4 %
Three-phase fault at bus 2    0.0100 + j0.0437 pu; 2.229 MVA, 3.22 kA from the grid
Three-phase fault at bus 3    0.0900 + j0.0637 pu; 0.907 MVA, 1.31 kA from the grid
Three-phase fault at bus 4    0.0500 + j0.0537 pu; 1.362 MVA, 1.97 kA from the grid
Short-circuit ratio at bus 4  123 for the one converter
Voltage band                  5 % either side of nominal
Relay law                     t = TMS * A / (M ** B - 1), M = current / pick-up current; A = 10 s, B = 1; grading margin 0.3 s
DC variant of feeder B        800 V between the poles; droop 5 % of that at rated current
```

**Rules for the labs.** A lab of this subject imports `network_design` and takes every parameter of the network from it; it restates none. A lesson that needs a variation (a longer cable, a weaker grid, the island) makes it an argument of its lab with the course network as the default, and says in its text what was varied. The voltage band, the relay law and the converter's fault current are assumed and are said to be assumed wherever they are used; a grid code or a relay standard is described in words and none of its numbers is reproduced. Nothing is a measurement.

## Lessons

Each lesson is a picture-first lesson in English and Chinese (`templates/lesson-template-visual.md`, `docs/curriculum-guide.md`). The worked example and the interactive figure named here are the ones the lesson carries; the numbers quoted are what the running design gives, and the lab of the lesson computes them again.

### 1. `per-unit-system`

- **Title:** The per-unit system: one base for the whole network · 标幺值系统：全网一个基准
- **Module:** `ps.per-unit`
- **In one line:** Convert a network with two voltage levels to per unit on a common base and back.
- **The reader can:**
  1. choose a power base and the voltage base of each zone of a network, and derive base current and base impedance
  2. convert a transformer, a cable, a load and a machine to per unit on the common base, and a percentage given on a rating to that base
  3. show that the ideal transformer disappears from the per-unit circuit, and say when it does not (a tap away from nominal)
  4. read a single-line diagram and draw the per-unit impedance diagram that belongs to it
- **Prerequisites:** `three-phase-fundamentals`
- **Worked example:** The course network on 100 kVA: base impedance 1210 Ω at 11 kV and 1.60 Ω at 400 V; cable A of 0.128 + j0.032 Ω becomes 0.08 + j0.02 pu; the generator's 0.25 pu on 60 kVA becomes 0.417 pu.
- **Interactive figure:** Power base, from 25 kVA to 1 MVA in seven steps: the per-unit impedances of the elements scale with it while every voltage in volts and every current in amperes stays where it was.
- **Batch:** 1

### 2. `lines-and-cables`

- **Title:** Lines and cables: resistance, reactance and voltage drop · 线路与电缆：电阻、电抗与电压降
- **Module:** `ps.components`
- **In one line:** Find the voltage drop and the loss of a feeder from the power it carries.
- **The reader can:**
  1. compute the series impedance and the charging power of a cable from its data per kilometre, and decide when the capacitance may be left out
  2. find the voltage drop and the loss of a feeder from P and Q with the short-line model, from the phasor diagram and from the approximation r p + x q
  3. explain why the ratio of resistance to reactance decides whether active or reactive power moves the voltage
  4. check a feeder against its current rating and against a voltage band
- **Prerequisites:** `per-unit-system`
- **Worked example:** Cable A of the course network carrying the 40 kW load: 0.08 + j0.02 pu, a drop of about 3.6 %, a loss of about 1.6 kW, and 6 var of charging that may be left out.
- **Interactive figure:** Length of the cable, from 100 m to 1200 m in twelve steps: the phasor diagram of the two ends, the voltage at the far end against the band and the loss.
- **Batch:** 1

### 3. `three-phase-transformer-connections`

- **Title:** Transformers in the network: connections, vector groups and taps · 电网中的变压器：联结方式、联结组别与分接头
- **Module:** `ps.transformers`
- **In one line:** Predict the ratio, the phase shift and the voltage drop of a three-phase transformer, and choose a tap.
- **The reader can:**
  1. predict the ratio and the phase shift of star and delta connections and read a vector group such as Dyn11
  2. place a transformer in the per-unit circuit as r + jx and compute its voltage drop and loss at a load
  3. say which connections let zero-sequence current pass and what an earthed star point does
  4. choose a tap position that brings a busbar back into the voltage band
- **Prerequisites:** `per-unit-system`, `transformer-design-for-converters`
- **Worked example:** T1 of the course network at the base case: 0.01 + j0.0387 pu, a drop of about 1.1 %; one tap step of 2.5 % on the 11 kV winding and what it does to bus 2 and bus 3.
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
- **Prerequisites:** `per-unit-system`, `phasors-impedance-and-ac-power`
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
- **Prerequisites:** `power-flow-problem-and-bus-admittance`, `python-for-engineering-calculations`
- **Worked example:** The base case of the course network: bus 3 at about 0.951 pu, just inside the band of 5 %; the grid supplies about 31.9 kW and 20.4 kvar, of which about 1.9 kW is lost.
- **Interactive figure:** Load at bus 3, from 0 to 60 kW in twelve steps: the voltages of the four buses against the band and the loss of the network.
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
- **Interactive figure:** Current of phase a against the other two, from 0 to 2 times in nine steps: the three sequence sets redrawn.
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
- **Interactive figure:** Kind of fault, four choices: the phasors of the three currents and of the three voltages at the fault.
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
- **Worked example:** The relay of cable A and the relay of the incomer of bus 2 with the assumed relay law: time settings that keep 0.3 s between them for a fault at bus 3; the 19 A of the converter in the island, which neither relay sees.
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
  3. explain what reactive support does to that limit, and what a constant-power load does beyond it
  4. relate the limit to the short-circuit power of the bus
- **Prerequisites:** `lines-and-cables`, `newton-raphson-power-flow`
- **Worked example:** Bus 3 of the course network behind 0.09 + j0.0637 pu: at power factor 0.9 lagging the limit is about 205 kW at a voltage near 0.50 pu, five times the load it carries.
- **Interactive figure:** Power factor of the load, eight steps from 0.8 lagging to 0.95 leading: the curve of voltage against power and its nose.
- **Batch:** 3

### 13. `frequency-control-and-droop`

- **Title:** Frequency control: inertia, droop and bringing the frequency back · 频率控制：惯量、下垂与频率恢复
- **Module:** `ps.grid-control`
- **In one line:** Compute the first rate of change of frequency, the steady deviation and the sharing between units after a load step.
- **The reader can:**
  1. explain why frequency shows the balance of generation and load, and compute the first rate of change of frequency from the inertia
  2. compute the steady frequency deviation and the share each unit takes from the droops
  3. tell primary, secondary and tertiary control apart by what each does and how fast
  4. simulate a load step with inertia, droop and a governor lag
- **Prerequisites:** `swing-equation-and-equal-area-criterion`, `feedback-loop-gain-and-stability-margins`
- **Worked example:** The generator set G alone on the island of the course network: a step of 10 kW gives 4.2 Hz/s at first and settles 0.42 Hz low with a droop of 4 %.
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
- **Prerequisites:** `three-phase-fundamentals`, `dq-frame-and-current-loop`, `feedback-loop-gain-and-stability-margins`
- **Worked example:** The inverter of the course at bus 4: a d-axis voltage of 326.6 V, 20.4 A on the d axis for 10 kW, the q-axis current its 11.1 kVA leaves for reactive power, and the gains of a 20 Hz PLL.
- **Interactive figure:** Bandwidth of the PLL, eight steps from 5 Hz to 100 Hz: the estimated angle after a phase jump of 20°.
- **Batch:** 3

### 15. `grid-codes-and-fault-ride-through`

- **Title:** Grid codes, reactive support and fault ride-through · 并网规范、无功支撑与故障穿越
- **Module:** `ps.grid-converters`
- **In one line:** State what a grid code asks of a converter in normal operation and during faults.
- **The reader can:**
  1. state the kinds of requirement a grid code makes: ranges of voltage and frequency, reactive capability, behaviour in a dip, power quality; and why each is made, without the numbers of any one code
  2. compute the voltage dip at the converter for a fault elsewhere in the network, and the reactive current the converter can add within its limit
  3. apply a characteristic of reactive power against voltage and find what it does to the bus voltage
  4. explain riding through a fault: stay connected, limit the current, support the voltage, return to power
- **Prerequisites:** `grid-following-converter-and-pll`, `symmetrical-fault-currents`
- **Worked example:** A three-phase fault at bus 3 of the course network leaves about 0.75 pu at bus 2 and bus 4; within 1.2 times its rated current the converter trades active for reactive current under an assumed characteristic.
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
- **Worked example:** Bus 4 of the course network has a short-circuit ratio of 123 for the one converter; the same converter behind a ratio of 3, 2 and 1.5, where the power limit comes down to its rating.
- **Interactive figure:** Short-circuit ratio, six steps from 20 down to 1.5: the voltage at the connection point against injected power, with its limit.
- **Batch:** 4

### 17. `grid-forming-converters`

- **Title:** Grid-forming converters: droop and virtual inertia · 构网型变换器：下垂与虚拟惯量
- **Module:** `ps.grid-converters`
- **In one line:** Contrast grid-forming with grid-following control and explain droop and virtual inertia.
- **The reader can:**
  1. contrast a converter that behaves as a voltage source with one that behaves as a current source, at a load step and at a fault
  2. derive the droop of frequency against power from the power-angle relation and compute the sharing it gives
  3. add virtual inertia and compute the first rate of change of frequency and the lowest point after a step
  4. state the limit: what the converter does when its current limit is reached
- **Prerequisites:** `weak-grids-and-short-circuit-ratio`, `frequency-control-and-droop`
- **Worked example:** The inverter of the course forming the island of the course network with a droop of 4 %: its share of a load step beside the generator set, and the frequency with a virtual inertia constant of 2 s.
- **Interactive figure:** Virtual inertia constant, seven steps from 0 to 5 s: the frequency of the island after a load step.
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
  2. describe a line-commutated and a voltage-source converter station by what each controls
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
- **Worked example:** The course network islanded at bus 1: the 40 kW load shared by the generator set and the converter, both with 4 % droop: 33.1 kW and 6.9 kW at 48.62 Hz.
- **Interactive figure:** Droop of the converter, eight steps from 1 % to 8 %: the share of the load each source takes and the frequency of the island.
- **Batch:** 4

## Batches

One pull request per batch, in this order; a batch is merged when the lessons it needs from another new subject are on main.

| Batch | Lessons | Needs on main from another new subject |
| --- | --- | --- |
| 1 | `per-unit-system`, `lines-and-cables`, `three-phase-transformer-connections`, `synchronous-generator-in-the-network` | nothing |
| 2 | `power-flow-problem-and-bus-admittance`, `newton-raphson-power-flow`, `symmetrical-fault-currents`, `symmetrical-components`, `unbalanced-faults`, `overcurrent-protection-and-coordination` | nothing |
| 3 | `swing-equation-and-equal-area-criterion`, `voltage-stability-and-the-pv-curve`, `frequency-control-and-droop`, `grid-following-converter-and-pll`, `grid-codes-and-fault-ride-through` | nothing |
| 4 | `weak-grids-and-short-circuit-ratio`, `grid-forming-converters`, `low-inertia-systems`, `hvdc-and-dc-distribution`, `microgrid-structure-and-droop-control` | nothing |

## Terms

The Chinese edition uses these words for these terms, in every lesson and every figure of the subject.

| English | Chinese |
| --- | --- |
| per unit | 标幺值 |
| base (power, voltage, impedance) | 基准值（基准功率、基准电压、基准阻抗） |
| single-line diagram | 单线图 |
| bus, busbar | 母线 |
| feeder | 馈线 |
| voltage drop | 电压降 |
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
| inertia constant | 惯性时间常数 |
| swing equation | 摇摆方程 |
| equal-area criterion | 等面积定则 |
| critical clearing time | 极限切除时间 |
| droop | 下垂 |
| rate of change of frequency | 频率变化率 |
| grid-following | 跟网型 |
| grid-forming | 构网型 |
| phase-locked loop (PLL) | 锁相环（PLL） |
| short-circuit ratio | 短路比 |
| weak grid | 弱电网 |
| fault ride-through | 故障穿越 |
| grid code | 并网规范 |
| virtual inertia | 虚拟惯量 |
| microgrid | 微电网 |
| islanding, island | 孤岛运行、孤岛 |
| relay | 继电器 |
| pick-up current | 动作电流 |
| grading margin | 时间级差 |
| circuit breaker | 断路器 |
| generator set | 发电机组 |
