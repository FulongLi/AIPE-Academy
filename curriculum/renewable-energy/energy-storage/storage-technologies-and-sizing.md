# Storage: energy, power and how often

> Module: `re.storage` · Energy storage, lesson 1 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/renewable-energy/re_storage_sizing.py`

The sun delivers at midday and the load asks in the evening. A store moves energy between the two. Whether it can do so is a matter of three things: how much it holds, how fast it takes and gives, and what it loses on the way.

## What you will be able to do

- Describe a store by its energy, its power, its duration and its round-trip efficiency, and place the kinds of storage on a map of power against duration.
- Size a store for a duty: moving the surplus of a day into the evening.
- Compute the round-trip efficiency of the battery path of a plant, link by link.

## The key picture

![A plot of the net power of the plant over the synthetic day: a hump above zero around midday, shaded as surplus, and areas below zero in the morning and the evening, shaded as deficit](../../../assets/renewable-energy/energy-storage/re06-duty.svg)

*Figure 1. The duty: the net power of the course plant over its synthetic day.*

Net power is the array plus the turbine less the load, all counted at the DC bus. Where it is positive there is a surplus to store, and where it is negative there is a deficit to cover. The two areas are energies, and the two peaks are powers.

On this day the surplus is 28.8 kWh and its peak is 5.75 kW. The deficit from the afternoon to midnight is 34.2 kWh and its peak is 8.06 kW. The day is synthetic and every parameter is assumed.

## Energy, power and duration

![Ten falling lines of state of charge against time, one for each discharge power from 1 to 10 kilowatts; the line of the highest power reaches the lower limit first](../../../assets/renewable-energy/energy-storage/re06-duration.svg)

*Figure 2. Discharging the battery of the plant at constant power. On the AIPE website the power can be changed.*

A store has an energy $$E$$ and a power $$P$$, and the two are separate ratings. Their quotient is the duration, the time the store lasts at full power:

$$
t = \frac{E}{P}
$$

The energy that counts is the usable one. A battery is worked between two limits of the state of charge, here 10 % and 90 %, to spare the cells.

Power is not free either. Asked for 10 kW at the bus, the battery runs at its current limit: it lasts 1.60 h and its resistance takes 3.8 % of the energy.

At 1 kW it lasts 16.5 h and the resistance takes 0.4 %. The loss in a resistance grows with the square of the current, as in [The steady-state equivalent circuit: conversion ratio with losses](../../power-electronics/dc-dc-conversion/steady-state-equivalent-circuit-and-efficiency.md).

## A map of power against duration

![A map on logarithmic axes with duration from a hundredth of a second to ten million seconds and power from a hundred watts to a gigawatt; five numbered boxes for capacitor, flywheel, battery, pumped hydro and hydrogen stand from left to right, and two dots mark the DC link and the battery of the plant](../../../assets/renewable-energy/energy-storage/re06-map.svg)

*Figure 3. Kinds of storage by power and duration: orders of magnitude, assumed.*

Kinds of storage differ most in duration. Capacitors and flywheels work for seconds to minutes, batteries for hours, pumped hydro for a night, and hydrogen for weeks to months. The boxes are orders of magnitude assumed for this picture; no product and no survey stands behind them.

The plant has two stores on this map. Its DC-link capacitor holds 320 J, which is 32 ms at 10 kW.

That dot lies left of every box: a link capacitor is sized to smooth the ripple of switching, not to store. The battery lasts 1.6 h, five orders of magnitude further to the right.

How often a store is cycled decides between the kinds as well. A store that moves the surplus of every day makes about one cycle a day, and its cells must bear that for years. Cycle life is not modelled here.

## Sizing for a duty

![Five horizontal bars: the energy a store would need for all the surplus, the energy of the battery of the plant, the largest surplus, the largest deficit and the power of the battery of the plant](../../../assets/renewable-energy/energy-storage/re06-sizing.svg)

*Figure 4. What the duty asks for and what the battery of the plant has.*

A duty sizes a store twice. Its energy follows from the area: to take all the surplus of this day and stay inside the limits, a battery would need 35.3 kWh nominal, counting its converter but not the resistance of its cells. Its power follows from the peaks: the largest surplus when charging and the largest deficit when discharging.

The battery of the plant has the power but not the energy. It can hold 58 % of the surplus. The rest must go to the grid or be given up, which is the subject of the later lessons on the plant as a whole.

## The round trip

![Six horizontal bars that shrink step by step from the energy taken from the DC bus to the energy returned to it: converter and cell resistance on charging, charge that does not come back, cell resistance and converter on discharging](../../../assets/renewable-energy/energy-storage/re06-round-trip.svg)

*Figure 5. What is left after each link of a round trip at full power.*

Energy that is stored passes every link twice. The round-trip efficiency is the energy returned over the energy taken, between the same two states of charge:

$$
\eta_{rt} = \frac{E_{out}}{E_{in}}
$$

It is a product of links, as in [Energy, power and efficiency: counting what a source delivers](../energy-conversion/energy-power-and-conversion-efficiency.md). Asked for 10 kW each way, the converter passes 98.0 % each way, the resistance of the cells 96.7 % in and 96.2 % out, and 99.5 % of the charge comes back.

## Worked example

The battery of the course plant. Every value is assumed.

1. 128 cells in series give 409.6 V nominal. With 50 Ah that is 20.5 kWh.
2. Used between 10 % and 90 %, it gives 16.4 kWh.
3. Its current limit of 25 A makes 10.2 kW at the nominal voltage. At full power the usable energy lasts 1.6 h.
4. A round trip at full power returns 88.9 % to the DC bus; at a tenth of that power, 94.9 %.
5. The surplus of the day is 28.8 kWh. A battery for all of it would need 35.3 kWh nominal.

These are results of a model with assumed parameters, not a measurement.

## Try it

```sh
python labs/renewable-energy/re_storage_sizing.py
python labs/renewable-energy/re_storage_sizing.py --power 5000
```

The script needs only Python. It takes the battery and the day from `plant_design.py`.

Predict first: the battery is discharged at half the power. Does it last exactly twice as long, a little longer or a little shorter?

## Check yourself

1. A store holds 12 kWh usable and may deliver 4 kW. What is its duration?
2. A battery of 30 kWh nominal is used between 20 % and 90 % of its charge. What is its usable energy?
3. A round trip passes a converter of 97 % twice and cells of 95 % once in each direction. What is its efficiency?
4. A day has a surplus of 18 kWh with a peak of 6 kW. Which of the two numbers sizes the energy of the store, and which its power?
5. Why does the same battery return a larger share of its energy when it is cycled slowly?

<details><summary>Answers</summary>

1. 12 kWh / 4 kW = 3 h.
2. 70 % of 30 kWh = 21 kWh.
3. 0.97 × 0.95 × 0.95 × 0.97 = 0.849, about 85 %.
4. The 18 kWh size the energy, with the limits of the state of charge and the losses added; the 6 kW size the power.
5. The loss in the resistance of the cells grows with the square of the current, and the energy moved grows only with the current. At a lower current a smaller share is lost.

</details>

## Where AIPE uses this

No AIPE tool sizes a store yet; the lab is the reference for these numbers. The battery stands once in [`plant_design.py`](../../../labs/renewable-energy/plant_design.py), and the next lesson opens it up as a circuit.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- MIT 10.626 — Electrochemical Energy Systems (Spring 2014), https://ocw.mit.edu/courses/10-626-electrochemical-energy-systems-spring-2014/
- MIT 22.081J — Introduction to Sustainable Energy (Fall 2010), https://ocw.mit.edu/courses/22-081j-introduction-to-sustainable-energy-fall-2010/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [From array to grid: system architectures and the DC link](../solar-photovoltaics/pv-inverter-architectures.md). Next: [The battery as a circuit: open-circuit voltage, resistance and state of charge](battery-models-and-state-of-charge.md).
