# Battery management: limits, balancing and charging

> Module: `re.batteries` · Battery technologies and management, lesson 2 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/renewable-energy/re_battery_charging.py`

A battery is a row of cells, and a row of cells is only as safe as the one nearest its limit. This lesson follows the system that watches every cell, and the charge it allows: first a current, then a voltage.

## What you will be able to do

- State what a battery management system watches and what it does at a limit.
- Follow a full charge at constant current and then constant voltage, and compute how long each phase lasts.
- Explain why cells in series drift apart, compute how long passive balancing takes, and describe how the converter carries out the charge.

## The key picture

![Two plots over two hours: the charging current, level and then falling steeply near the end, and the cell voltage, nearly flat for long, then rising steeply to its limit and level from there](../../../assets/renewable-energy/energy-storage/re08-charge.svg)

*Figure 1. A full charge of the battery of the plant: current and cell voltage against time.*

A charge has two phases. In the first the converter holds the current and the cell voltage follows from the state of charge. In the second the cell has reached the highest voltage it may see, the converter holds that voltage, and the current dies away by itself.

The battery is that of the course plant: 128 cells in series behind a bidirectional converter. Every parameter is assumed, and the open-circuit voltage is a typical shape with assumed numbers.

## What the management system watches

![A single-line diagram of battery, contactor, converter and DC bus, with a block below that takes cell voltages, temperatures and the current and gives a current limit to the converter and a command to the contactor](../../../assets/renewable-energy/energy-storage/re08-watch.svg)

*Figure 2. The battery management system between the cells and the converter.*

The battery management system measures the voltage of every cell, the current of the pack and temperatures along it, and it keeps an estimate of the state of charge, as [The battery as a circuit](battery-models-and-state-of-charge.md) showed. Each quantity has a window. A cell may not rise above its highest voltage nor fall below its lowest; the current has a limit in both directions; and a cell that is too cold must not be charged, one that is too hot not used at all.

At a limit the system has two means. It can lower the current it allows the converter, down to zero, which is the normal way. If that fails, it opens the contactor and the pack is off.

## Two phases

![Two plots against the state of charge: the charging current, level and falling near the end, and the cell voltage above the dashed open-circuit voltage, meeting its limit shortly before the end](../../../assets/renewable-energy/energy-storage/re08-phases.svg)

*Figure 3. Current and cell voltage against the state of charge. On the AIPE website the charging current can be changed.*

While a current $$i$$ flows into the cell, its voltage $$v$$ stands above the open-circuit voltage $$v_{oc}$$ at that state of charge $$s$$ by the drop across its resistances $$R_0$$ and $$R_1$$, once the RC pair has settled:

$$
v = v_{oc}(s) + i\,(R_0 + R_1)
$$

So the cell reaches its limit before it is full, and the earlier the larger the current. At that moment the pack takes 11.7 kW, the most of the whole charge.

Up to there the time follows from the charge to be stored. With the capacity $$Q$$, the coulombic efficiency $$\eta_c$$ and the states of charge $$s_0$$ and $$s_1$$ at the start and at the end of the phase:

$$
t_{CC} = \frac{(s_1 - s_0)\,Q}{\eta_c\,I}
$$

From there the voltage is held. As the cell fills, its open-circuit voltage closes in on the limit, the drop that is left shrinks, and the current falls with it. The charge ends at an agreed small current.

## Cells drift apart

![Three falling straight lines of the charge by which one cell is ahead of the others against time; the middle one reaches zero after ten hours](../../../assets/renewable-energy/energy-storage/re08-balance.svg)

*Figure 4. Passive balancing: the charge by which one cell is ahead, against time.*

Cells in series carry the same current, but no two cells are quite alike in capacity and in the charge they lose at rest. After many cycles one cell is ahead. It reaches its voltage limit first, the charge must stop for all, and the others stay short of full.

Passive balancing puts a resistor across the cell that is ahead and bleeds it with a small current $$I_{bal}$$, as heat. A lead of $$\Delta Q$$ takes

$$
t = \frac{\Delta Q}{I_{bal}}
$$

It is slow, and it need not be fast: cells drift over weeks.

## The converter carries it out

![A block diagram: a voltage loop with a PI controller and a limiter gives the reference of the battery current; a current loop with a PI controller gives the duty cycle of the converter; the battery current and the cell voltage are fed back](../../../assets/renewable-energy/energy-storage/re08-control.svg)

*Figure 5. The control of the converter during a charge.*

The two phases need no switch between two controllers. The outer loop holds the cell voltage at its limit, and its output, the reference of the current, is limited to the charging current.

Early in the charge the voltage is far below the limit, the limiter is active, and the current loop holds the current. When the voltage arrives, the outer loop comes out of the limit and takes over.

This is the structure of [Cascaded loops, limits and anti-windup](../../power-electronics/modelling-and-control/cascaded-loops-limits-and-anti-windup.md). The limit of the management system enters at the same place: it lowers the limiter.

## Worked example

The battery of the course plant, charged in full from the bottom of its window. Every value is assumed.

1. Each of the 128 cells must stay between 2.50 V and 3.65 V, and the pack current within 25 A.
2. From 10 % at 25 A the cell stands 0.125 V above its open-circuit voltage. It reaches 3.65 V at 95.8 %, after 1.73 h.
3. At that voltage the current falls to the cut-off of 2.5 A in a further 0.20 h. The charge ends at 99.6 %, after 1.92 h.
4. A cell that is 1 Ah ahead is balanced at 0.1 A in 10 h. Left as it is, it keeps 0.41 kWh of the pack out of use.

These are results of a model with assumed parameters, not a measurement.

## Try it

```sh
python labs/renewable-energy/re_battery_charging.py
python labs/renewable-energy/re_battery_charging.py --current 5
python labs/renewable-energy/re_battery_charging.py --imbalance 2
```

The script needs only Python. It takes the cells, the limits and the balancing current from `plant_design.py`.

Predict first: the pack is charged at 5 A instead of 25 A. Is the phase at constant voltage longer or shorter?

## Check yourself

1. A cell of 100 Ah is charged from 20 % to 80 % at 40 A; take the coulombic efficiency as one. How long does it take?
2. A cell has an open-circuit voltage of 3.40 V and a resistance of 4 mΩ in all. What is its voltage while 30 A flow into it?
3. The same cell may not exceed 3.65 V. At which open-circuit voltage does the phase at constant current end, at 30 A?
4. One cell is 0.6 Ah ahead and the balancing current is 0.15 A. How long does balancing take?
5. Why must the charge of a series pack stop when its first cell is full, although the others are not?

<details><summary>Answers</summary>

1. 60 Ah/40 A = 1.5 h.
2. 3.40 V + 30 A × 0.004 Ω = 3.52 V.
3. At 3.65 V − 0.12 V = 3.53 V.
4. 0.6 Ah/0.15 A = 4 h.
5. All cells carry the same current, so charging the others further would push the full cell above its voltage limit. The limit holds for every cell, not for the average.

</details>

## Where AIPE uses this

No AIPE tool models a charge yet; the lab is the reference for these numbers. The cell is the one of the lesson before, with the same open-circuit voltage and the same resistances, taken from `plant_design.py`.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- MIT 10.626 — Electrochemical Energy Systems (Spring 2014), https://ocw.mit.edu/courses/10-626-electrochemical-energy-systems-spring-2014/
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [The battery as a circuit: open-circuit voltage, resistance and state of charge](battery-models-and-state-of-charge.md). Next: [Wind turbines: the power in the wind and the power curve](../wind-energy/wind-turbine-power-and-control-regions.md).
