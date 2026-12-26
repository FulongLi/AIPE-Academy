# Energy, power and efficiency: counting what a source delivers

> Module: `re.conversion` · Energy conversion fundamentals, lesson 1 · Level: beginner · Suggested time: 40 minutes · Lab: `labs/renewable-energy/re_energy_and_efficiency.py`

A solar array and a wind turbine are bought by their rated power, but a site lives on energy, hour after hour. This lesson gives the numbers that lead from one to the other: the energy of a day, the capacity factor and the efficiency of a chain of conversions.

## What you will be able to do

- Compute the energy of a day from a power curve, and from it the full-load hours and the capacity factor of a source.
- Estimate what sunlight and wind offer per square metre.
- Multiply the efficiencies along a conversion chain and find its weakest link.

## The key picture

![A single-line diagram: a photovoltaic array, a battery and a wind turbine each stand behind a converter on a common DC bus; below the bus an inverter leads to an AC bus with the site load and the network](../../../assets/renewable-energy/energy-conversion/re01-plant.svg)

*Figure 1. The course plant: array, battery and wind turbine on one DC bus, and one inverter to the network.*

Every lesson of this course computes with this one plant. A photovoltaic array, a battery and a small wind turbine each feed a common DC bus through a converter of their own, and one inverter joins the bus to the network and to the load of the site.

All its parameters are representative and assumed: they describe no product and no site. Time comes from one synthetic day. Irradiance, wind speed and load are formulas of the hour, written in the design file of the plant, and no measured series stands behind them.

## Power is a rate, energy is its area

![A plot over 24 hours with three curves: the array peaks at noon, the turbine wanders at a low level, the load has a small bump in the morning and a large one in the evening; the areas under the array and turbine curves are shaded](../../../assets/renewable-energy/energy-conversion/re01-day.svg)

*Figure 2. Power of array, turbine and load over the synthetic day, and the energy gathered so far. On the AIPE website the hour can be changed.*

Power $$P$$ says how fast energy is delivered, in watts. Energy $$E$$ is what has been delivered, in watt-hours: one kilowatt held for one hour is one kilowatt-hour (kWh). On a plot of power against time, energy is the area under the curve:

$$
E = \int_0^{T} P(t)\,dt \approx \sum_k P_k\,\Delta t
$$

Here $$T$$ is the period counted, one day. The lab adds the samples $$P_k$$ of the day, one every quarter of an hour ($$\Delta t$$), which is the sum of [Rates, areas and first-order equations](../../foundations/mathematics/rates-areas-and-first-order-equations.md).

The curves show why the two quantities must be kept apart. The array reaches by far the highest power of the two sources for a few hours, yet the load takes the largest area, because it never stops.

## Full-load hours and capacity factor

![Two plots over 24 hours: the power curve of the array and of the turbine, each with a rectangle at the height of the rating that has the same area as the curve](../../../assets/renewable-energy/energy-conversion/re01-full-load.svg)

*Figure 3. Each rectangle stands at the rated power and holds the energy of the day.*

A source rarely runs at its rating $$P_{rated}$$. Its full-load hours $$t_{FL}$$ say how long it would have to run at the rating to deliver the same energy, and the capacity factor $$CF$$ is that time as a share of the period $$T$$:

$$
t_{FL} = \frac{E}{P_{rated}}, \qquad CF = \frac{E}{P_{rated}\,T}
$$

A capacity factor belongs to a source at a site over a period, not to the machine alone: the sun sets and the wind drops, whatever the hardware could do. Even at noon the array stays below its rating, which holds for cool cells, and the energy is counted at the DC bus, behind its converter.

One synthetic day shows the idea. The value of a year needs the sun and the wind of a year.

## What the resource offers

![A curve of the power of the wind per square metre against wind speed, rising ever more steeply, and a dashed horizontal line for sunlight at noon, which the curve crosses near twelve metres per second](../../../assets/renewable-energy/energy-conversion/re01-resource.svg)

*Figure 4. Power per square metre: wind against its speed, and sunlight at noon.*

Sunlight arrives as a power per area, the irradiance $$G$$. On a clear day at noon it is about 1000 W/m² on a surface that faces the sun. Moving air of density $$\rho$$ and speed $$v$$ carries its kinetic energy through every square metre it crosses:

$$
p_{wind} = \tfrac{1}{2}\,\rho\,v^3
$$

The cube rules everything in wind power: a wind twice as fast carries eight times the power. At 6 m/s, the mean speed of the site, a square metre of wind carries 132 W, far less than full sunlight, but it may do so at night as well. The mean power of a wind that varies is higher than that, because the cube weighs the windy hours most.

## A chain multiplies

![Two groups of horizontal bars that shrink from link to link: from the wind to the network the bars fall to well under half after the rotor; from the array terminals to the network they stay close to full length](../../../assets/renewable-energy/energy-conversion/re01-chain.svg)

*Figure 5. What is left after each link of a chain, as a share of what entered it.*

No converter passes on all it receives. Its efficiency $$\eta$$ is the power it delivers over the power it takes, and along a chain the efficiencies multiply:

$$
\eta = \eta_1\,\eta_2 \cdots \eta_n
$$

A chain is therefore never better than its weakest link. From the wind to the network that link is the rotor, which takes less than half of the power of the wind that meets it. That is physics more than workmanship: the air must still flow away behind the rotor, so no rotor can take it all.

The electronic links lose a few per cent each.

## Worked example

The course plant on its synthetic day. Every value is assumed.

1. The array is rated 8.84 kW and delivers 53.1 kWh to the DC bus: 6.0 h at full load, a capacity factor of 25.0 %.
2. The turbine is rated 5 kW and delivers 24.1 kWh: 4.8 h at full load, a capacity factor of 20.1 %.
3. The load takes 101.2 kWh. The two sources together deliver 77.2 kWh to the DC bus, which is 76.3 % of it before the loss of the inverter, and not at the hours at which the load asks for it.
4. From the wind to the network: 0.42 for the rotor, 0.90 for generator and rectifier and 0.988 for the inverter multiply to 0.373.

These are calculations on an assumed plant and a synthetic day, not a measurement.

## Try it

```sh
python labs/renewable-energy/re_energy_and_efficiency.py
python labs/renewable-energy/re_energy_and_efficiency.py --hour 12
python labs/renewable-energy/re_energy_and_efficiency.py --wind-speed 6
```

The script needs only Python. It takes every parameter from [the design file of the plant](../../../labs/renewable-energy/plant_design.py), which prints the whole design when it is run.

Predict first: by noon, has the load taken half of the energy of its day?

## Check yourself

1. An array rated 3 kW delivers 12 kWh in a day. What are its full-load hours and its capacity factor for that day?
2. The wind rises from 5 m/s to 10 m/s. By which factor does its power per square metre grow?
3. Three links have the efficiencies 0.95, 0.90 and 0.60. What is the efficiency of the chain, and which link is worth improving first?
4. A load takes a steady 2 kW all day. A source delivers 48 kWh that day, all of it around noon. Does the source cover the load?
5. Why is the capacity factor of an array far below one even with perfect hardware?

<details><summary>Answers</summary>

1. 12 kWh/3 kW = 4 h at full load; 4 h/24 h = 16.7 %.
2. By 2 × 2 × 2 = 8: the power goes with the cube of the speed.
3. 0.95 × 0.90 × 0.60 = 0.513. The link of 0.60: the chain cannot be better than it.
4. In energy yes: 2 kW × 24 h = 48 kWh. In power no: without a store the load has nothing at night, and the source has a surplus at noon.
5. The rating holds for full sunlight on the array. At night there is none, and in the morning, in the evening and under cloud there is less.

</details>

## Where AIPE uses this

No AIPE tool computes the energy balance of a day yet; the lab is the reference for these numbers. What it takes from elsewhere is the plant: [`plant_design.py`](../../../labs/renewable-energy/plant_design.py) holds every parameter of the course plant once, and the inverter in it is the 10 kW inverter of the power-electronics lessons, beginning with [From DC to three-phase AC: the two-level bridge](../../power-electronics/ac-dc-and-dc-ac/two-level-inverter-switching-states.md).

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- MIT 22.081J — Introduction to Sustainable Energy (Fall 2010), https://ocw.mit.edu/courses/22-081j-introduction-to-sustainable-energy-fall-2010/
- MIT 8.21 — The Physics of Energy (Fall 2009), https://ocw.mit.edu/courses/8-21-the-physics-of-energy-fall-2009/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Next: [Modules, strings and shade](../solar-photovoltaics/pv-modules-strings-and-partial-shading.md).
