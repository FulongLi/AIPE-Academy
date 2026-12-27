# Variability: ramps, smoothing and curtailment

> Module: `re.integration` · Grid integration and stability, lesson 2 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/renewable-energy/re_ramps_smoothing.py`

A network can live with a plant that gives less in the afternoon than at noon. What troubles it is generation that falls within half a minute. One small plant does not matter, and many plants spread over an area even each other out; the lesson takes one plant to see the mechanism. This lesson measures how fast the output of the plant changes under a cloud, and what it takes to slow that down.

## What you will be able to do

- Measure variability as the ramp of a power curve over a time step, and compute the ramp that a passing cloud causes.
- Compute the battery power and energy that hold the plant to a ramp limit.
- Compare smoothing by storage with curtailment by what each loses, and say what headroom lets a plant offer to frequency control.

## The key picture

![A plot of power against time over ten minutes: the array falls steeply within thirty seconds, the output of the plant falls along a straight line and meets it later, and the area between them is shaded](../../../assets/renewable-energy/grid-integration-and-systems/re12-cloud.svg)

*Figure 1. The array and the output of the plant while the cloud comes. On the AIPE website the allowed ramp can be changed.*

The cloud of the synthetic day crosses the array in half a minute. The array follows the light at once, and so would the plant. If the output may change only at a limited rate, something must supply the difference: the shaded area, which is energy from the battery.

The cloud, its edge and the ramp limit are those of the course plant. They are assumed, and the day is synthetic; no measured irradiance stands behind it.

## Measuring a ramp

![Five horizontal bars: the largest ramp of the array measured over windows of thirty seconds, one minute, five minutes and fifteen minutes, each far shorter than the one before, and the ramp limit of the plant](../../../assets/renewable-energy/grid-integration-and-systems/re12-window.svg)

*Figure 2. The largest ramp of the array through the cloud, measured over windows of different length.*

A ramp is a change of power $$\Delta P$$ over a time $$\Delta t$$, and it is usual to give it as a share of the rated power $$P_{rated}$$ per minute:

$$
r = \frac{\Delta P}{\Delta t\;P_{rated}}
$$

The number depends on the window. The same cloud is a ramp of 94.0 % per minute over 30 s, of 47.1 % over a minute and of 3.2 % over a quarter of an hour. A series sampled every fifteen minutes, such as the day of this course, cannot show what a cloud does.

## Power and energy for smoothing

![Two plots against the allowed ramp: the battery power, falling in a straight line, and the battery energy, falling steeply at first and then slowly](../../../assets/renewable-energy/grid-integration-and-systems/re12-need.svg)

*Figure 3. Battery power and energy that the coming cloud asks for, against the allowed ramp.*

Let the array fall by $$\Delta P$$ much faster than the output may follow at the rate $$R$$, in watts per second. The battery must at first supply nearly the whole step, and the difference then shrinks in a straight line, a triangle whose area is the energy:

$$
P_{b} \approx \Delta P, \qquad E_{b} \approx \frac{\Delta P^2}{2\,R} - \frac{\Delta P\,T}{2}
$$

The second term takes off what the array itself still gives during the time $$T$$ that the edge takes. Losses in the battery are left out.

So the limit hardly changes the power the battery needs, but the energy roughly doubles when the allowed ramp is halved. Both are small against a battery sized to move energy through the day: smoothing asks for power, briefly.

## Storing or curtailing

![A plot of power against time while the cloud goes: the array rises steeply, the output rises along a straight line and meets it later; the area between them is shaded](../../../assets/renewable-energy/grid-integration-and-systems/re12-going.svg)

*Figure 4. The array and the output of the plant while the cloud goes.*

When the cloud goes, the array offers more than the output may take yet. The battery can store the surplus. Or the tracker can hold the array back, away from its maximum power point: that is curtailment, and the shaded energy is simply not harvested.

When the cloud comes, curtailment has nothing to offer. Power that is no longer there cannot be held back. Only a store, or power that was held back beforehand, fills that gap.

## Headroom

![A plot over 24 hours of two curves of the same shape, one a fixed distance under the other; the band between them is shaded](../../../assets/renewable-energy/grid-integration-and-systems/re12-headroom.svg)

*Figure 5. The array held one kilowatt below what it could give, over the synthetic day.*

Power held back beforehand is headroom. A plant that runs below what it could give can raise its output at once, when a cloud comes or when the frequency of the network falls.

It pays for this all day. Holding back up to one kilowatt of what the array could give costs 10.7 kWh of the 53.1 kWh of the day.

## Worked example

The course plant under the cloud of its synthetic day. Every value is assumed.

1. The cloud lets 35 % of the irradiance through and crosses the array in 30 s. The array at the DC bus falls from 7.39 kW to 2.69 kW, by 4.70 kW.
2. That is 94.0 % of the inverter rating of 10 kW per minute, where the plant is to keep to 10 %.
3. To keep to it the battery supplies up to 4.20 kW and 165 Wh, and after 283 s the output has met the array. That is 41 % of the power of the battery.
4. When the cloud goes, the array rises by 3.66 kW. The battery takes up to 3.16 kW and 94 Wh; without it, that energy is not harvested.

These are calculations on an assumed plant and a synthetic cloud, not a measurement.

## Try it

```sh
python labs/renewable-energy/re_ramps_smoothing.py
python labs/renewable-energy/re_ramps_smoothing.py --ramp-limit 0.05
python labs/renewable-energy/re_ramps_smoothing.py --ramp-limit 0.4
```

The script needs only Python. It takes the cloud, its edge, the ramp limit and the battery from `plant_design.py`.

Predict first: the ramp limit is halved. What happens to the battery power, and what to the battery energy?

## Check yourself

1. The power of a plant rated 12 kW falls by 3 kW in 20 s. What is the ramp, as a share of the rating per minute?
2. That plant may change its output by 10 % of its rating per minute. How long does the output need to follow a fall of 3 kW?
3. Estimate the energy the battery supplies meanwhile, taking the fall as sudden.
4. Why can curtailment smooth a rising edge and not a falling one?
5. A series of the same plant has one value every 15 minutes, and its largest change between two values is 3 kW. Which ramp does it show, and why does that mislead?

<details><summary>Answers</summary>

1. 3 kW in a third of a minute is 9 kW per minute, 75 % of 12 kW per minute.
2. 10 % of 12 kW is 1.2 kW per minute, so 3 kW/1.2 kW per minute = 2.5 min.
3. A triangle: 3 kW × 2.5 min/2 = 3.75 kW·min, which is 62.5 Wh.
4. On a rising edge the array offers more than the output may take, and the surplus can be left unharvested. On a falling edge the array offers less, and nothing can be left out to make up for it.
5. 3 kW/15 min = 0.2 kW per minute, 1.7 % of the rating per minute. The series cannot tell a change that took 15 minutes from one that took 20 seconds.

</details>

## Where AIPE uses this

No AIPE tool computes ramps yet; the lab is the reference for these numbers. It evaluates the day of `plant_design.py` every second through the edges of the cloud, which the fifteen-minute samples of the day pass by.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- MIT 22.081J — Introduction to Sustainable Energy (Fall 2010), https://ocw.mit.edu/courses/22-081j-introduction-to-sustainable-energy-fall-2010/
- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Wind turbines: the power in the wind and the power curve](../wind-energy/wind-turbine-power-and-control-regions.md). Next: [A hybrid plant: array, turbine and battery on one DC bus](pv-storage-hybrid-system.md).
