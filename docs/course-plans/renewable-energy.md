# Renewable Energy: course plan

This is the plan the writer of Renewable Energy works from. It was made before any of its lessons was written and it stays
after they are: a lesson's block says what was intended, the lesson says what was done. `curriculum/map.json` holds
the same lessons in the same order, and `tests/test_course_plans.py` holds the two together: slug, module, title,
one-line objective and prerequisites of a planned entry are those of its block here, and a written lesson keeps the
module, the titles and the prerequisites its block names. How three writers work side by side, which files each owns
and what was learned from the first course is in [README.md](README.md).

Scope and order follow what university courses in the subject commonly cover, as judged for this repository. No
textbook was opened, quoted or followed for it, and every figure of the lessons is to be an original drawing.

## Scope and order

Fifteen lessons in eleven modules, in the order of the map, beside the reference lesson on the solar cell that the subject already has. The course goes from energy, power and efficiency, through photovoltaics from the string to the tracking converter and the array on its inverter, to storage and the battery, and to the wind turbine and its generator; then what a feeder can take and how variable the output is, the plant as one power balance, its energy management, and a design study.

No module was merged or dropped. The order of the modules changed in two places: the module on PV systems now follows the tracking lesson directly, so that photovoltaics is taught in one run from the cell to the inverter, and storage comes before wind. Two lessons were added to the earlier list: the yield of an array over a day, and variability with ramps and smoothing. The hybrid lesson now covers array, turbine and battery on one DC bus.

## Taught elsewhere, and not again here

- **The solar cell, its I-V curve, the maximum power point and a first perturb-and-observe:** `solar-pv-fundamentals`, the reference lesson of this subject (thirteen-section form, English only). It stays as it is: a side entrance of the reading order that leads into the course. `pv-modules-strings-and-partial-shading` builds on it, and `maximum-power-point-tracking` takes tracking to the array on its converter.
- **The diode:** `diodes-and-transistors-as-switches` (Foundations). **The boost converter** that tracks the maximum power point: `boost-converter-fundamentals`. **The inverter, its dq current loop and its filter:** `dq-frame-and-current-loop`, `output-filters-l-lc-lcl`. The lessons here use them and add what the source asks of them.
- **Synchronising to the grid, grid codes and riding through a fault, weak grids, grid-forming control, microgrids and droop:** the lessons of Power Systems on the converter in the grid. The lessons here do not teach them again.
- **Voltage drop on a feeder:** `lines-and-cables` (Power Systems); the hosting-capacity lesson turns it round into a rise.
- **The induction machine and slip**, which the doubly-fed generator rests on: `induction-machine-slip-and-equivalent-circuit` (Machines and Drives).
- **A design as a table of requirement, value, margin and evidence:** `converter-specification-to-design-review`.

## The running design: the course plant

One plant around the inverter of the power-electronics course: a photovoltaic array of 2 strings of 18 modules behind a boost converter, a battery of 128 cells behind a bidirectional converter and a 5 kW wind turbine behind an active rectifier, all on the 800 V DC bus of the 10 kW inverter, which stands at bus 4 of the course network of Power Systems. The module is the synthetic 60-cell module of the existing lab `labs/renewable-energy/pv_model.py`, which therefore stays. One synthetic day (irradiance, temperature, wind speed, load, tariff) carries every lesson that needs time. The day has a surplus at noon and a larger deficit in the evening, so that the battery has work to do and cannot do all of it; it starts and ends at half charge. A cloud with edges of 30 s gives the ramp. `labs/renewable-energy/plant_design.py` holds every number and every formula of that day once.

`python labs/renewable-energy/plant_design.py` prints the design; this is its output, and a test keeps it so:

```text
DC bus and inverter                     800 V, 1 mF, voltage loop at 50.25 Hz; 10 kW to the 400 V network at bus 4 of the course network, efficiency 98.8 %
PV module                               60 cells, 245.6 W at 29.63 V and 8.288 A, open circuit 37.5 V (standard test conditions)
PV array                                2 strings of 18 modules: 8.84 kW at 533.4 V and 16.58 A; open circuit 675 V, short circuit 18 A
PV array, cold                          open circuit 749 V at a cell temperature of -10 degC: below the 800 V bus
PV cell temperature                     ambient + 30 K per 1000 W/m2
PV converter                            boost, 20 kHz, 2 mH, efficiency 98 %; duty cycle 0.333 at the maximum power point
Tracking                                perturb the array voltage by 4 V every 50 ms
Battery                                 128 cells in series, 50 Ah: 409.6 V nominal, 20.48 kWh
Battery cell                            2.50 V to 3.65 V, 3.2 V nominal; 3 mOhm in series, 2 mOhm with 30 s in the RC pair
Battery cell, open circuit              2.80 V at 0 %, 3.20 V at 10 %, 3.25 V at 20 %, 3.30 V at 50 %, 3.33 V at 80 %, 3.35 V at 90 %, 3.65 V at 100 %
Battery pack                            320 V to 467.2 V; 384 mOhm in series, 256 mOhm with 117 F
Battery limits                          25 A (0.5 C), 10.24 kW at nominal voltage; state of charge 10 % to 90 %: 16.38 kWh; 50 % at midnight, at the start and at the end of the day
Battery, full charge                    at 25 A up to 3.65 V per cell, then at that voltage until the current has fallen to 2.5 A
Battery efficiencies                    converter 98 % each way, coulombic 99.5 %; balancing current 0.1 A
Battery, measurement errors             pack current 0.1 A, cell voltage 5 mV
Kinds of storage (orders of magnitude)  capacitor 1 s to 100 s, 1 kW to 1 MW; flywheel 10 s to 1000 s, 10 kW to 10 MW; battery 1000 s to 10^5 s, 1 kW to 100 MW; pumped hydro 10^4 s to 10^5 s, 10 MW to 1 GW; hydrogen 10^5 s to 10^7 s, 1 MW to 1 GW
Wind turbine                            4.6 m rotor (16.62 m2), 5 kW at the DC bus; power coefficient 0.42 at tip-speed ratio 7; generator and active rectifier 90 %
Wind turbine, speeds                    cut-in 3 m/s, rated 10.91 m/s (317 rpm), cut-out 20 m/s; air 1.225 kg/m3
Wind turbine, doubly-fed variant        the same rating with a slip of 30 % either side of synchronous speed: 1.15 kW through the rotor converter at the top of the range, 23 % of the rating
Wind at the site                        Weibull distribution, shape 2, scale 6.77 m/s, mean 6 m/s
Synthetic day                           96 samples of 15 min; sun from 6 h to 18 h, 1000 W/m2 at noon; cloud from 13 h to 14.5 h leaves 35 %, each edge in 30 s
Ramp limit                              10 % of the inverter rating per minute
Synthetic day, energies                 sun 6.68 kWh/m2, PV 53.1 kWh (46.8 kWh with the cloud), wind 24.1 kWh, load 101.2 kWh
Synthetic day, extremes                 PV peak 7.77 kW, load peak 9.40 kW, wind 3.0 to 9.0 m/s, ambient 8 to 22 degC
Tariff (made up)                        0.30 per kWh from 17 h to 21 h, 0.15 otherwise; 0.05 for export
```

**Rules for the labs.** A lab of this subject imports `plant_design` and takes every parameter of the plant and every series of the day from it; it restates none. The day is synthetic and every lesson that uses it says so in its text and under its figures: no measured series and no data set stand behind it. A parameter that a lesson needs and the design does not hold is asked for and added to the design, not to a lab. If a lesson is ever given a real series, the series is openly licensed, its licence and source are named, and the plan is changed first. The cell voltages, the power-coefficient curve and the tariff are assumed and are said to be assumed wherever they are used; no manufacturer's data and no standard's table is reproduced. Nothing is a measurement.

## Lessons

Each lesson is a picture-first lesson in English and Chinese (`templates/lesson-template-visual.md`, `docs/curriculum-guide.md`). The worked example and the interactive figure named here are the ones the lesson carries; the numbers quoted are what the running design gives, and the lab of the lesson computes them again.

### 1. `energy-power-and-conversion-efficiency`

- **Title:** Energy, power and efficiency: counting what a source delivers · 能量、功率与效率：衡量一个电源能提供多少
- **Module:** `re.conversion`
- **In one line:** Compare sources by energy, capacity factor and conversion efficiency.
- **The reader can:**
  1. tell power from energy and compute the energy of a day from a power curve
  2. compute a capacity factor and full-load hours and compare sources by them
  3. multiply the efficiencies along a conversion chain and find its weakest link
  4. estimate a resource: the power of sunlight and of wind per square metre
- **Prerequisites:** `quantities-units-and-estimation`, `rates-areas-and-first-order-equations`
- **Worked example:** The synthetic day of the course plant: 53.1 kWh from the 8.84 kW array, 24.1 kWh from the 5 kW turbine and 101.2 kWh of load; six full-load hours for the array.
- **Interactive figure:** Hour of the day, twelve steps of two hours: the power of array, turbine and load and the energy each has gathered so far.
- **Batch:** 1

### 2. `pv-modules-strings-and-partial-shading`

- **Title:** Modules, strings and shade · 组件、组串与遮挡
- **Module:** `re.pv`
- **In one line:** Predict the I-V curve of a string, also with a shaded module and bypass diodes.
- **The reader can:**
  1. build the curve of a string and of an array from the curve of a module
  2. check a string against the voltage window of its converter, cold and hot
  3. predict the curve of a string with one shaded module, with and without bypass diodes, and its two maxima
  4. estimate what mismatch costs and what a shaded cell has to stand
- **Prerequisites:** `solar-pv-fundamentals`, `diodes-and-transistors-as-switches`
- **Worked example:** The array of the course plant: 2 strings of 18 modules, 8.84 kW at 533 V; 749 V on open circuit at −10 °C, below the 800 V bus; one module of a string in shade.
- **Interactive figure:** Irradiance on the one shaded module, eleven steps from 0 to 1000 W/m²: the power curve of the string, which has two maxima over the middle of that range.
- **Batch:** 1

### 3. `maximum-power-point-tracking`

- **Title:** Maximum power point tracking: how the converter finds the point and stays on it · 最大功率点跟踪：变换器如何找到并守住最大功率点
- **Module:** `re.mppt`
- **In one line:** Follow perturb-and-observe and incremental-conductance tracking on a converter-fed array.
- **The reader can:**
  1. explain why a fixed load misses the maximum power point and how the duty cycle of a boost converter sets the array voltage
  2. follow perturb-and-observe step by step and compute what its steady oscillation costs
  3. explain incremental conductance and compare the two
  4. show how tracking fails: a local maximum under shade, a fast change of irradiance
- **Prerequisites:** `pv-modules-strings-and-partial-shading`, `boost-converter-fundamentals`
- **Worked example:** The array of the course plant on its boost converter: a duty cycle of 0.333 at 533 V; steps of 4 V every 50 ms and the power they give away around the maximum.
- **Interactive figure:** Size of the step, six values from 1 V to 32 V: the time to find the maximum again after the cloud and the power lost in steady state, on a logarithmic scale.
- **Batch:** 1
- **As written:** The time is counted from open circuit to the maximum, not from the end of the cloud. Under the cloud of the design the voltage of the maximum moves by 11 V only, because the cell temperature follows the irradiance, and every step finds it again within half a second, so that time would not have told the steps apart. What the cloud does show is how far the tracker strays while the edge passes (up to 111.6 V with steps of 1 V, 21.0 V with the 4 V of the design, the worst of five starts); that is the third read-out, and each frame draws the array voltage through the edge above the two logarithmic curves. In the shade case one module of each string is shaded: with one string shaded alone the array has a single maximum and nothing traps the tracker.

### 4. `solar-resource-and-array-yield`

- **Title:** Sun on the array: resource, temperature and yield · 阵列上的阳光：资源、温度与发电量
- **Module:** `re.pv-systems`
- **In one line:** Estimate the energy an array yields in a day from irradiance and temperature.
- **The reader can:**
  1. say, without computing it, what tilt, orientation and season change in the irradiance an array receives
  2. compute the energy of a day from an irradiance curve and the rating of an array: peak-sun hours
  3. correct for cell temperature and for the losses on the way: the performance ratio
  4. say what a real yield estimate needs that a synthetic day does not have
- **Prerequisites:** `pv-modules-strings-and-partial-shading`, `energy-power-and-conversion-efficiency`
- **Worked example:** The synthetic day of the course plant: 6.68 kWh/m² would give 59.0 kWh at the rating; cell temperature and converter leave 53.1 kWh at the DC bus, a ratio of 0.90.
- **Interactive figure:** Share of the irradiance that the cloud lets through, ten steps from 100 % to 10 %: the power of the day and its energy.
- **Batch:** 2

### 5. `pv-inverter-architectures`

- **Title:** From array to grid: system architectures and the DC link · 从阵列到电网：系统结构与直流母线
- **Module:** `re.pv-systems`
- **In one line:** Compare string, central and module-level conversion and state what the grid-side inverter controls.
- **The reader can:**
  1. compare central, string and module-level conversion by what each tracks and what shade costs in each
  2. size an array against an inverter: voltage window, current, the ratio of the two ratings and clipping
  3. explain the voltage loop of the DC link: the power balance of the capacitor sets the current reference of the inverter
  4. list what the grid-side inverter does besides delivering power: synchronise, limit its current, disconnect
- **Prerequisites:** `solar-resource-and-array-yield`, `maximum-power-point-tracking`, `dq-frame-and-current-loop`, `cascaded-loops-limits-and-anti-windup`
- **Worked example:** The array of the course plant on the 10 kW inverter with its 1 mF DC link: a ratio of 0.88 with 2 strings; with 3 strings 13.3 kW of array, and what the inverter clips of the array's power on the synthetic day.
- **Interactive figure:** Number of strings, from 1 to 4: the power of the array over the day against the 10 kW of the inverter and the energy that is clipped.
- **Batch:** 2

### 6. `storage-technologies-and-sizing`

- **Title:** Storage: energy, power and how often · 储能：能量、功率与循环次数
- **Module:** `re.storage`
- **In one line:** Describe a store by energy, power and duration and size one for a duty.
- **The reader can:**
  1. describe a store by energy, power, duration, round-trip efficiency and cycle life
  2. place the kinds of storage on a map of power against duration, by orders of magnitude
  3. size a store for a duty: moving the surplus of a day into the evening
  4. compute the round-trip efficiency of the battery path of a plant
- **Prerequisites:** `energy-power-and-conversion-efficiency`, `steady-state-equivalent-circuit-and-efficiency`
- **Worked example:** The battery of the course plant: 20.5 kWh, of which 16.4 kWh are used, at up to 10.2 kW, which is 1.6 h at full power; the round trip through the converter and the resistance of the cells, each passed twice.
- **Interactive figure:** Power of the discharge, ten steps from 1 kW to 10 kW: how long the usable energy lasts and what share of it the resistance of the cells takes.
- **Batch:** 2

### 7. `battery-models-and-state-of-charge`

- **Title:** The battery as a circuit: open-circuit voltage, resistance and state of charge · 把电池看成电路：开路电压、内阻与荷电状态
- **Module:** `re.batteries`
- **In one line:** Describe a battery by an equivalent circuit and estimate its state of charge.
- **The reader can:**
  1. describe a cell by its open-circuit voltage against state of charge, a series resistance and one RC pair, and say what each stands for
  2. compute the terminal voltage through a current pulse and read the three parameters back from it
  3. estimate the state of charge by counting charge, explain why that drifts, and correct it at rest with the open-circuit voltage, which a flat curve makes hard
  4. compute heat and efficiency at a current
- **Prerequisites:** `storage-technologies-and-sizing`, `capacitors-inductors-and-rc-rl-transients`
- **Worked example:** The battery of the course plant at half charge: 422.4 V at rest; 25 A take 9.6 V at once and 6.4 V more within about a minute, and turn 400 W into heat.
- **Interactive figure:** State of charge, eleven steps from 0 to 100 %: the open-circuit voltage and the terminal voltage at 25 A in and out.
- **Batch:** 2

### 8. `battery-management-and-charging`

- **Title:** Battery management: limits, balancing and charging · 电池管理：限值、均衡与充电
- **Module:** `re.batteries`
- **In one line:** Explain what a battery management system watches and follow a charge at constant current and constant voltage.
- **The reader can:**
  1. state what a battery management system watches and what it does at a limit
  2. follow a full charge at constant current and then constant voltage and compute how long each phase lasts
  3. explain why cells in series drift apart and compute how long passive balancing takes
  4. describe how the bidirectional converter carries out the charge: a current loop inside a voltage limit
- **Prerequisites:** `battery-models-and-state-of-charge`, `cascaded-loops-limits-and-anti-windup`
- **Worked example:** The battery of the course plant charged in full from 10 % at 25 A: the cell reaches 3.65 V near 96 %, and the current then falls to the 2.5 A at which the charge ends; one cell 1 Ah ahead is balanced at 0.1 A in ten hours.
- **Interactive figure:** Charging current, ten steps from 2.5 A to 25 A: the time to full and the part of it spent at constant voltage.
- **Batch:** 2

### 9. `wind-turbine-power-and-control-regions`

- **Title:** Wind turbines: the power in the wind and the power curve · 风力机：风中的功率与功率曲线
- **Module:** `re.wind`
- **In one line:** Compute the power a turbine takes from the wind and explain the regions of its power curve.
- **The reader can:**
  1. compute the power of the wind through a rotor and the share a turbine can take, with its limit
  2. explain the tip-speed ratio and why a variable rotor speed keeps the power coefficient at its best
  3. draw the power curve with cut-in, rated and cut-out speed and name what controls the turbine in each region
  4. compute the energy of a year from a distribution of wind speeds, and the capacity factor
- **Prerequisites:** `energy-power-and-conversion-efficiency`
- **Worked example:** The turbine of the course plant: a 4.6 m rotor in 8 m/s meets 5.2 kW of wind and delivers 1.97 kW; rated 5 kW at 10.9 m/s and 317 rpm; the capacity factor at a mean of 6 m/s.
- **Interactive figure:** Wind speed, eleven steps from 2 m/s to 22 m/s: the operating point on the power curve and on the curve of the power coefficient.
- **Batch:** 3

### 10. `wind-generator-and-converter-concepts`

- **Title:** Wind generators and their converters · 风力发电机及其变换器
- **Module:** `re.wind`
- **In one line:** Compare doubly-fed and full-converter wind turbines.
- **The reader can:**
  1. compare a fixed-speed induction generator, a doubly-fed generator and a generator behind a full converter by speed range and converter rating
  2. explain why the converter of a doubly-fed generator carries the slip power only, and compute its rating for a speed range
  3. follow the power of the course turbine through generator, active rectifier, DC bus and inverter, and say which stage controls the rotor speed and which the DC bus
- **Prerequisites:** `wind-turbine-power-and-control-regions`, `induction-machine-slip-and-equivalent-circuit`, `force-torque-and-back-emf`, `two-level-inverter-switching-states`
- **Worked example:** The turbine of the course plant: 5 kW through a permanent-magnet generator and an active rectifier onto the 800 V bus; a doubly-fed generator of the same rating with a speed range of 30 % either side passes 1.15 kW through its rotor converter at the top of the range, about a quarter of its rating.
- **Interactive figure:** Wind speed, nine steps from 4 m/s to 12 m/s: the slip of a doubly-fed generator and how its power divides between stator and rotor, the rotor power changing sign on the way.
- **Batch:** 3

### 11. `hosting-capacity-and-voltage-rise`

- **Title:** Voltage rise and hosting capacity: how much a feeder can take · 电压抬升与承载力：一条馈线能接纳多少
- **Module:** `re.integration`
- **In one line:** Estimate the voltage rise a plant causes on a feeder and how reactive power limits it.
- **The reader can:**
  1. compute the voltage rise at a connection point from the injected P and Q and the impedance of the feeder
  2. find the hosting capacity of a feeder for a voltage band, and what else limits it
  3. show how absorbing reactive power or curtailing active power lowers the rise, and what each costs
  4. explain reverse power flow and why the case to check is the least load with the most generation
- **Prerequisites:** `pv-inverter-architectures`, `lines-and-cables`
- **Worked example:** The course plant at bus 4 of the course network with no load on the feeder: 10 kW raise the voltage by 0.5 %; the band of 5 % is reached near 100 kW, which is also the rating of T1.
- **Interactive figure:** Generation connected at the bus, eleven steps from 0 to 120 kW: the voltage at the connection point at the least load, against the band.
- **Batch:** 3

### 12. `variability-ramps-and-smoothing`

- **Title:** Variability: ramps, smoothing and curtailment · 波动性：功率爬坡、平滑与限电
- **Module:** `re.integration`
- **In one line:** Quantify the ramp of a plant under a passing cloud and size what smooths it.
- **The reader can:**
  1. measure variability: the ramp of a power curve over a time step
  2. compute the ramp that a passing cloud causes and the battery power and energy that hold it to a limit
  3. compare smoothing by storage with curtailment by what each loses
  4. say what headroom lets a plant offer to frequency control
- **Prerequisites:** `pv-inverter-architectures`, `storage-technologies-and-sizing`
- **Worked example:** The cloud of the synthetic day covers the array in 30 s and leaves 35 %: the array falls by about 4.7 kW, which is 94 % of the inverter rating per minute against the limit of 10 %; the battery power and energy that hold the plant to the limit.
- **Interactive figure:** Allowed ramp, eight steps from 5 % to 100 % of the rating per minute: the battery power and energy that the cloud asks for.
- **Batch:** 3

### 13. `pv-storage-hybrid-system`

- **Title:** A hybrid plant: array, turbine and battery on one DC bus · 混合电站：光伏、风电与电池共用一条直流母线
- **Module:** `re.hybrid-systems`
- **In one line:** Simulate the power balance of a plant with PV, wind and a battery over a day.
- **The reader can:**
  1. describe coupling on the DC side and on the AC side and say which converter holds the DC bus
  2. write the power balance of the DC bus and simulate a day step by step: state of charge and exchange with the grid
  3. compute the self-consumption and the self-sufficiency of the day
  4. find where a limit binds: the rating of the inverter, the power of the battery, its window of state of charge
- **Prerequisites:** `variability-ramps-and-smoothing`, `battery-management-and-charging`, `wind-turbine-power-and-control-regions`
- **Worked example:** The synthetic day of the course plant: 53.1 kWh of sun, 24.1 kWh of wind and 101.2 kWh of load, the battery at half charge at midnight and again at the end: what is imported, what is exported, and the self-sufficiency.
- **Interactive figure:** Hour of the day, twelve steps of two hours: the power between array, turbine, battery, load and grid, and the state of charge.
- **Batch:** 4

### 14. `rule-based-and-optimal-dispatch`

- **Title:** Energy management: a rule, and something better than a rule · 能量管理：规则调度与优化调度
- **Module:** `re.energy-management`
- **In one line:** Schedule storage against a tariff with a rule and with a small optimisation.
- **The reader can:**
  1. state the dispatch problem: what is decided, what constrains it, what it costs
  2. apply a rule (charge from the surplus, discharge into the load) and compute the cost of the day under a tariff
  3. improve on the rule with the tariff in view: pose a small optimisation and solve it by search in plain Python
  4. say what a forecast adds and what a wrong forecast costs
- **Prerequisites:** `pv-storage-hybrid-system`, `python-for-engineering-calculations`
- **Worked example:** The synthetic day of the course plant under the made-up tariff (0.30 from 17 h to 21 h, 0.15 otherwise, 0.05 for export): the cost without a battery, with the rule and with the best schedule that ends the day at half charge.
- **Interactive figure:** Usable capacity of the battery, seven steps from none to about twice the design's: the schedule of the rule and the best schedule in each frame, with the cost by the rule, the cost by the best schedule and what the search saves. The price in the peak hours is not swept in a figure: the picture moves at one step only, so the lesson gives that in a sentence with its two numbers.
- **Batch:** 4

### 15. `renewable-system-design-study`

- **Title:** A design study: sizing array, battery and inverter for a site · 设计研究：为一个场址确定光伏、电池与逆变器容量
- **Module:** `re.system-design`
- **In one line:** Size PV, storage and converter ratings for a site from load and resource data.
- **The reader can:**
  1. turn a load profile and a resource into requirements: energy, peak power, a target of self-sufficiency
  2. size array, battery and inverter by sweeping them and reading where more adds little, by self-sufficiency and by the cost of the day under the tariff
  3. check the design against the limits met in the course: string voltage, inverter rating, voltage rise on the feeder, battery current
  4. write the design as a table of requirement, value, margin and evidence, as the design review of the power-electronics course does
- **Prerequisites:** `rule-based-and-optimal-dispatch`, `hosting-capacity-and-voltage-rise`, `converter-specification-to-design-review`
- **Worked example:** The course plant on its synthetic day: the self-sufficiency and the cost of the day against battery size for 1, 2 and 3 strings, and the table that shows what 2 strings and 20.5 kWh give and where more adds little.
- **Interactive figure:** Capacity of the battery, eleven steps from 0 to 40 kWh: the self-sufficiency of the day for 1, 2 and 3 strings.
- **Batch:** 4

## Batches

One pull request per batch, in this order; a batch is merged when the lessons it needs from another new subject are on main.

| Batch | Lessons | Needs on main from another new subject |
| --- | --- | --- |
| 1 | `energy-power-and-conversion-efficiency`, `pv-modules-strings-and-partial-shading`, `maximum-power-point-tracking` | nothing |
| 2 | `solar-resource-and-array-yield`, `pv-inverter-architectures`, `storage-technologies-and-sizing`, `battery-models-and-state-of-charge`, `battery-management-and-charging` | nothing |
| 3 | `wind-turbine-power-and-control-regions`, `wind-generator-and-converter-concepts`, `hosting-capacity-and-voltage-rise`, `variability-ramps-and-smoothing` | `lines-and-cables` (Power Systems, batch 1); `force-torque-and-back-emf` and `induction-machine-slip-and-equivalent-circuit` (Machines and Drives, batches 1 and 2) |
| 4 | `pv-storage-hybrid-system`, `rule-based-and-optimal-dispatch`, `renewable-system-design-study` | nothing |

## Terms

The Chinese edition uses these words for these terms, in every lesson and every figure of the subject.

| English | Chinese |
| --- | --- |
| irradiance | 辐照度 |
| standard test conditions | 标准测试条件 |
| maximum power point | 最大功率点 |
| fill factor | 填充因子 |
| module, string, array | 组件、组串、阵列 |
| bypass diode | 旁路二极管 |
| partial shading | 局部遮挡 |
| maximum power point tracking (MPPT) | 最大功率点跟踪（MPPT） |
| perturb and observe | 扰动观察法 |
| incremental conductance | 电导增量法 |
| performance ratio | 性能比 |
| capacity factor | 容量系数 |
| full-load hours | 满发小时数 |
| clipping (by the inverter) | 限功率 |
| converter | 变换器 |
| state of charge | 荷电状态 |
| open-circuit voltage | 开路电压 |
| round-trip efficiency | 充放电效率 |
| battery management system | 电池管理系统 |
| balancing | 均衡 |
| constant current, constant voltage | 恒流、恒压 |
| power coefficient | 风能利用系数 |
| tip-speed ratio | 叶尖速比 |
| cut-in, rated, cut-out wind speed | 切入风速、额定风速、切出风速 |
| doubly-fed generator | 双馈发电机 |
| hosting capacity | 承载力 |
| voltage rise | 电压抬升 |
| curtailment (of wind, of PV) | 限电（弃风、弃光） |
| ramp | 功率爬坡 |
| self-consumption | 自发自用率 |
| self-sufficiency | 自给率 |
| dispatch | 调度 |
| tariff | 电价 |
| synthetic (of a series) | 合成的（指数据序列） |
