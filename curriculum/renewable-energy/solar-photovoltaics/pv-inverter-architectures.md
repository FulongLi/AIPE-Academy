# From array to grid: system architectures and the DC link

> Module: `re.pv-systems` · PV systems, inverters and grid interfaces, lesson 2 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/renewable-energy/re_pv_inverter_sizing.py`

Between the modules and the network stand one or more converters, and where they stand decides what shade costs and how the array is sized. The last of them, the inverter, has one more task that is easy to overlook: it must pass on exactly what arrives.

## What you will be able to do

- Compare central, string and module-level conversion by what each tracks and what shade costs in each.
- Size an array against an inverter: voltage window, current, the ratio of the two ratings and clipping.
- Explain the voltage loop of the DC link and list what the grid-side inverter does besides delivering power.

## The key picture

![Three single-line diagrams on one AC bus: two strings joined on one inverter; two strings with a converter each on a DC bus and one inverter; two modules with an inverter each](../../../assets/renewable-energy/solar-photovoltaics/re05-architectures.svg)

*Figure 1. Three places for the tracker: the array, the string, the module.*

A tracker holds one voltage, as [Maximum power point tracking](maximum-power-point-tracking.md) showed. In the central arrangement all strings share that voltage.

With a converter for each string, every string has its own. At module level every module has a converter and a maximum of its own.

The course plant has one boost converter for its two strings and one inverter behind it. All its parameters are assumed.

## What shade costs in each

![Four horizontal bars on an axis that starts at 8 kilowatts: the unshaded array, then module-level, string and central conversion with one shaded module, each shorter than the one before](../../../assets/renewable-energy/solar-photovoltaics/re05-shade.svg)

*Figure 2. Power of the array with one module in shade, for the three places of the tracker.*

Take the shaded module of [Modules, strings and shade](pv-modules-strings-and-partial-shading.md), at 500 W/m², in one of the two strings.

At module level only the shaded module itself gives less: 8.72 kW. With a tracker for each string the shaded string bypasses that module and the other string is untouched: 8.60 kW. One tracker for the array must find a voltage that suits both strings and suits neither: 8.55 kW.

The differences are small here because one module of 36 is shaded. They grow with the shade, and they are bought with converters: 36 of them at module level, each with its own losses and its own cost, which this comparison leaves out.

## Sizing the array against the inverter

![A plot over 24 hours of the array power at the DC bus, a hill that peaks at noon, and a dashed horizontal line for what the inverter can take](../../../assets/renewable-energy/solar-photovoltaics/re05-ratio.svg)

*Figure 3. The array at the DC bus over the synthetic day, against the inverter. On the AIPE website the number of strings can be changed.*

Three checks size an array. The voltage: the open-circuit voltage of the cold string, 749 V, stays below the 800 V bus, and strings in parallel do not change it. The current: it grows with every string, and converter and cables must carry it. The power, as the ratio of the two ratings:

$$
r = \frac{P_{array,rated}}{P_{inverter,rated}}
$$

A ratio above one is common, because an array seldom reaches its rating, as [Sun on the array](solar-resource-and-array-yield.md) showed. When it does offer more than the inverter can take, the tracker leaves the maximum power point and the surplus stays unharvested. That is clipping.

## The DC link and its voltage loop

![A block diagram: the error of the DC voltage passes a PI controller that gives the reference of the active current; the current loop gives the power sent to the network, which is subtracted from the power of the array, and the difference charges the capacitor](../../../assets/renewable-energy/solar-photovoltaics/re05-link.svg)

*Figure 4. The voltage loop of the DC link.*

The capacitor $$C$$ of the DC link is a store, and a small one. Its voltage $$v_{dc}$$ moves with the difference between the power $$p_{in}$$ that arrives and the power $$p_{out}$$ that leaves:

$$
C\,v_{dc}\,\frac{dv_{dc}}{dt} = p_{in} - p_{out}
$$

The tracker decides what arrives. The inverter must therefore send on whatever keeps the voltage still: a PI controller on the voltage error sets the reference of the active current $$i_d$$ of [The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md). With the peak phase voltage $$\hat V$$ of the network,

$$
p_{out} = \tfrac{3}{2}\,\hat V\,i_d
$$

This is an outer loop round an inner one, as in [Cascaded loops, limits and anti-windup](../../power-electronics/modelling-and-control/cascaded-loops-limits-and-anti-windup.md). The link of the plant holds 320 J, the rated power for 32 ms, so the loop has no time to waste.

In the plant the crossover of this loop is set at 50 Hz, a decade below that of the current loop inside it. Every value is assumed.

## What else the inverter must do

![A single-line diagram from the DC bus through the inverter, a filter and a breaker to the network, with a controller that takes the current and the voltage and gives the switching signals and the command to the breaker](../../../assets/renewable-energy/solar-photovoltaics/re05-duties.svg)

*Figure 5. The grid side of the plant and its controller.*

Delivering power is one duty of three. The inverter must synchronise: its current has to follow the frequency and the phase of the network voltage, which it measures. It must limit its current, since the switches carry no more than they are built for; at the limit the voltage loop can pass on no more, and the tracker has to give way.

And it must disconnect when the voltage or the frequency of the network leaves the range it may work in, or when the network is gone. Grid codes say when and how fast. They differ from place to place and are not reproduced here.

## Worked example

The array of the course plant on its inverter of 10 kW, on the synthetic day. Every value is assumed.

1. Two strings are rated 8.84 kW, a ratio of 0.88. Their peak at the DC bus is 7.77 kW, nothing is clipped, and 52.4 kWh reach the network.
2. Three strings are rated 13.3 kW, a ratio of 1.33. They offer up to 11.65 kW where the inverter can take 10.12 kW.
3. The inverter then clips 3.6 kWh over 3.5 h, which is 4.5 % of what the array offers, and 75.1 kWh reach the network.
4. The link of 1 mF at 800 V stores 320 J.

These are calculations on an assumed plant and a synthetic day, not a measurement.

## Try it

```sh
python labs/renewable-energy/re_pv_inverter_sizing.py
python labs/renewable-energy/re_pv_inverter_sizing.py --strings 3
python labs/renewable-energy/re_pv_inverter_sizing.py --strings 4
```

The script needs only Python. It takes the array, the inverter and the day from `plant_design.py` and the shaded string from the lab of the lesson on shade.

Predict first: a fourth string adds a third to the array of three. Does the energy that reaches the network grow by a third as well?

## Check yourself

1. An array rated 6 kW stands on an inverter rated 5 kW. What is the ratio of the ratings?
2. On a clear day that array offers up to 5.3 kW at the DC bus, and the inverter can take 5.1 kW. Is anything clipped?
3. A DC link of 2 mF stands at 700 V, and 2.8 kW more arrive than leave. How fast does the voltage rise?
4. A string is added in parallel to an array. Which of the three checks change?
5. Why does conversion at module level lose least under shade, and what is its price?

<details><summary>Answers</summary>

1. 6 kW/5 kW = 1.2.
2. Yes, round noon: up to 0.2 kW of what the array offers is not harvested.
3. $$dv/dt = \Delta p/(C\,v)$$ = 2800 W/(0.002 F × 700 V) = 2000 V/s, 2 V in every millisecond.
4. The current and the ratio of the ratings grow. The voltage stays: strings in parallel share one voltage.
5. Every module works at its own maximum, so a shaded module holds no other back. The price is one converter for every module.

</details>

## Where AIPE uses this

No AIPE tool sizes an array against an inverter yet; the lab is the reference for these numbers. The inverter is the one of the power-electronics lessons, `inverter_core.py`, and the plant takes its rating, its DC link and its network voltage from there.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- MIT EC.S07 — Photovoltaic Solar Energy Systems (Fall 2004), https://ocw.mit.edu/courses/ec-s07-photovoltaic-solar-energy-systems-fall-2004/
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Sun on the array: resource, temperature and yield](solar-resource-and-array-yield.md). Next: [Storage: energy, power and how often](../energy-storage/storage-technologies-and-sizing.md).
