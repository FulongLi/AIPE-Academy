# A hybrid plant: array, turbine and battery on one DC bus

> Module: `re.hybrid-systems` · Microgrids and hybrid energy systems, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/renewable-energy/re_hybrid_plant.py`

Each part of the plant has had a lesson of its own. Now they run together for a day. The whole is one equation, the power balance of the DC bus, applied ninety-six times.

## What you will be able to do

- Describe coupling on the DC side and on the AC side, and say which converter holds the DC bus.
- Write the power balance of the DC bus and simulate a day step by step: the state of charge and the exchange with the network.
- Compute the self-sufficiency and the self-consumption of the day, and find where a limit binds.

## The key picture

![A single-line diagram: array, battery and wind turbine each behind a numbered converter on a common DC bus, and a fourth converter, the inverter, from the bus to the AC bus with the site load and the network](../../../assets/renewable-energy/grid-integration-and-systems/re13-plant.svg)

*Figure 1. The course plant and the duty of each of its four converters.*

Four converters meet on the bus, and each has one duty. Converter 1 holds the array at its maximum power point, as in [Maximum power point tracking: how the converter finds the point and stays on it](../solar-photovoltaics/maximum-power-point-tracking.md). Converter 3 sets the speed of the rotor, as in [Wind turbines: the power in the wind and the power curve](../wind-energy/wind-turbine-power-and-control-regions.md).

Neither of them asks what the bus needs. The inverter, converter 4, does: it holds the voltage of the DC bus by passing on whatever arrives, in either direction, as in [From array to grid: system architectures and the DC link](../solar-photovoltaics/pv-inverter-architectures.md).

That leaves converter 2. The power of the battery is the one free choice in the plant, and choosing it is what energy management means.

## Coupling on the DC side and on the AC side

![Two single-line diagrams on one AC bus: on the left array and battery share a DC bus and one inverter, on the right each has an inverter of its own](../../../assets/renewable-energy/grid-integration-and-systems/re13-coupling.svg)

*Figure 2. An array and a battery, coupled on the DC side and on the AC side.*

The course plant is coupled on the DC side. The battery is charged from the array without passing the inverter, and one inverter serves all. Its rating then bounds everything the plant can send out at once.

Coupled on the AC side, the battery has an inverter of its own. It can be added to a plant that already stands, and it can be placed elsewhere. In return, energy from the array to the battery and back to the load passes an inverter three times instead of once.

## The balance, step by step

![Two plots over the day: above, the power of the array, the turbine and the load; below, the power of the battery and the exchange with the network, with a vertical line at one hour](../../../assets/renewable-energy/grid-integration-and-systems/re13-day.svg)

*Figure 3. The powers of the plant through its synthetic day. On the AIPE website the hour can be changed.*

With $$p_b$$ the power of the battery at the bus, positive on discharge, and $$\eta$$ the efficiency of the inverter, the bus and the AC side each have a balance:

$$
p_{pv} + p_w + p_b = p_{inv}
$$

$$
\eta\,p_{inv} + p_{imp} = p_{load} + p_{exp}
$$

The rule of this lesson is the simplest one. A surplus charges the battery and a deficit discharges it; only what the battery cannot take or give crosses to the network. The battery itself is the circuit of [The battery as a circuit: open-circuit voltage, resistance and state of charge](../energy-storage/battery-models-and-state-of-charge.md), whose state of charge moves with the charge that passes.

At noon the array delivers 7.77 kW and the turbine 0.37 kW, and the load takes 2.41 kW. The battery charges with 5.70 kW, and nothing crosses to the network.

## The state of charge and its limits

![A plot of the state of charge over the day: it falls to the lower limit by about five, stays there until nine, rises to the upper limit by about thirteen, stays there, falls to half by eighteen and stays there; the hours in which it is held are shaded](../../../assets/renewable-energy/grid-integration-and-systems/re13-soc.svg)

*Figure 4. The state of charge through the day, and the hours in which the battery is held: full, empty, or at the reserve of the rule.*

The day must be able to repeat, so it ends where it began: at 50 %. After noon the rule therefore stops the discharge at that level. It is one rule among several: the plain rule, without that stop, would empty the battery in the evening and begin the next day at the lower limit.

A limit binds where the curve is flat. The battery is full for 3.5 h of the afternoon, and the surplus of those hours is exported. From 18 h it rests at the level of midnight, the reserve that the rule keeps, and the evening peak is imported.

Two other limits never bind on this day. The inverter carries at most 7.90 kW of its 10 kW, and the battery current stays below its limit. On this day the energy of the battery is the bottleneck, not its power.

## Self-sufficiency and self-consumption

![Two stacked bars of the energy of the load: without the battery, a part straight from array and turbine and a part imported; with the battery, a third part through the battery, and less imported](../../../assets/renewable-energy/grid-integration-and-systems/re13-shares.svg)

*Figure 5. Where the energy of the load comes from, without the battery and with it.*

Two shares describe such a day. Self-sufficiency is the share of the load that the plant covers itself. Self-consumption is the share of the generation that stays on the site, with the export referred to the DC bus:

$$
\text{self-sufficiency} = 1 - \frac{E_{imp}}{E_{load}}
$$

$$
\text{self-consumption}
$$

$$
{} = 1 - \frac{E_{exp}/\eta}{E_{pv} + E_w}
$$

The first asks how much the site still needs the network, the second how much of its own harvest it uses. A plant much larger than its load scores high on the first and low on the second.

## Worked example

The synthetic day of the course plant. Every value is assumed.

1. The array delivers 53.1 kWh and the turbine 24.1 kWh to the DC bus. The load takes 101.2 kWh.
2. Without the battery, 53.4 kWh are imported and 28.5 kWh exported. The self-sufficiency is 47.2 %.
3. With the battery, from 50 % at midnight back to 50 %, 37.3 kWh are imported and 11.1 kWh exported.
4. The self-sufficiency is then 63.1 % and the self-consumption 85.4 %.
5. The battery has moved 16.1 kWh to the load and lost 1.2 kWh on the way.

These are results of a model with assumed parameters, not a measurement.

## Try it

```sh
python labs/renewable-energy/re_hybrid_plant.py
python labs/renewable-energy/re_hybrid_plant.py --hour 19
```

The script needs only Python. It takes the plant and the day from `plant_design.py`.

Predict first: at 19 h the load is at its peak. Is the battery discharging?

## Check yourself

1. At one moment the array delivers 6 kW and the turbine 1 kW to the bus, and the battery charges with 3 kW. What power enters the inverter?
2. The inverter of question 1 has an efficiency of 98 % and the load takes 2 kW. What crosses to the network, and in which direction?
3. A site uses 80 kWh in a day and imports 30 kWh. What is its self-sufficiency?
4. Its plant generates 60 kWh at the DC bus, and 9.8 kWh are exported through an inverter of 98 %. What is its self-consumption?
5. Why does the battery of the course plant not help in the evening peak, although it was full in the afternoon?

<details><summary>Answers</summary>

1. 6 kW + 1 kW − 3 kW = 4 kW.
2. 0.98 × 4 kW = 3.92 kW on the AC side; 1.92 kW are exported.
3. 1 − 30/80 = 62.5 %.
4. The export is 10 kWh at the DC bus, so 1 − 10/60 = 83 %.
5. The rule discharges it into the first deficit it meets, and it must end the day at the charge it began with. By the time the peak comes it is back at that level. A better rule would wait, and for that it must know the hours ahead.

</details>

## Where AIPE uses this

No AIPE tool simulates a plant over a day yet; the lab is the reference for these numbers. Its parts are the labs of the earlier lessons, and the plant stands once in [`plant_design.py`](../../../labs/renewable-energy/plant_design.py).

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- MIT 22.081J — Introduction to Sustainable Energy (Fall 2010), https://ocw.mit.edu/courses/22-081j-introduction-to-sustainable-energy-fall-2010/
- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Variability: ramps, smoothing and curtailment](variability-ramps-and-smoothing.md). Next: [Energy management: a rule, and something better than a rule](rule-based-and-optimal-dispatch.md).
