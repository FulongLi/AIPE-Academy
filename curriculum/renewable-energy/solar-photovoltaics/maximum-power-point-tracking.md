# Maximum power point tracking: how the converter finds the point and stays on it

> Module: `re.mppt` · Maximum power point tracking, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/renewable-energy/re_mppt_tracking.py`

An array has one voltage at which it gives its most, and that voltage moves with the light and the temperature. The converter has to find it without knowing the curve, and to stay on it while the curve changes.

## What you will be able to do

- Explain why a fixed load misses the maximum power point and how the duty cycle of a boost converter sets the array voltage.
- Follow perturb and observe step by step, compute what its steady oscillation costs, and compare it with incremental conductance.
- Show how tracking fails: on a local maximum under shade, and during a fast change of irradiance.

## The key picture

![A circuit: a photovoltaic array feeds an inductor, a transistor to the lower line and a diode to the capacitor of the DC bus; a block named tracker takes the voltage and current of the array and sets the duty cycle of the transistor](../../../assets/renewable-energy/solar-photovoltaics/re03-converter.svg)

*Figure 1. The array on its boost converter; the tracker sets the duty cycle.*

The array of the plant stands behind the converter of [The boost converter: a higher voltage from a lower one](../../power-electronics/dc-dc-conversion/boost-converter-fundamentals.md). Its output is the DC bus, which the inverter holds at a fixed voltage $$V_{bus}$$. With the duty cycle $$d$$ of the switch, the ideal converter in continuous conduction then fixes the voltage at its input, the array:

$$
V_{array} = (1-d)\,V_{bus}
$$

The tracker is a small program. It measures the voltage and the current of the array, $$v$$ and $$i$$ in the figure, and moves $$d$$, and with it the array voltage, to where their product is largest. The capacitor across the array keeps that voltage steady while the switch works.

## A fixed load is right only once

![Two curves of array power against voltage, for full and for half the light, each with its maximum near 530 volts; a dashed parabola for a fixed resistance passes through the upper maximum and meets the lower curve far to the left of its maximum](../../../assets/renewable-energy/solar-photovoltaics/re03-duty.svg)

*Figure 2. Power of the array against its voltage at two irradiances, and the power a fixed resistance takes.*

A resistance $$R$$ takes the power $$V^2/R$$, the dashed curve. Chosen as 32.2 Ω it meets the maximum in full light. At half the light the current of the array has halved while the voltage of its maximum has hardly moved, so the same resistance pulls the array down to 286 V and takes 2.54 kW of the 4.35 kW on offer.

The converter does better because it sets a voltage, not a resistance. The second axis of the figure shows the duty cycle for each array voltage.

## Perturb and observe

![A staircase of array voltage against time that falls in equal steps from open circuit to the voltage of the maximum power point and then steps up and down over three voltages](../../../assets/renewable-energy/solar-photovoltaics/re03-climb.svg)

*Figure 3. Perturb and observe from open circuit: the climb and the steady oscillation.*

The simplest tracker knows nothing about the array. Every period it changes the voltage by one step $$\Delta V$$ and compares the power with the power before. If the power rose it keeps its direction; if it fell it turns round.

It therefore never rests. At the maximum it steps past, turns, and steps past on the other side: three voltages, visited for ever. Near the maximum power $$P_{mp}$$, which lies at the voltage $$V_{mp}$$, the curve is close to a parabola with a constant $$k$$,

$$
P \approx P_{mp} - k\,(V - V_{mp})^2
$$

so the power given away grows roughly with the square of the step. A step half as large costs about a quarter of the power and takes twice as long to arrive.

## Incremental conductance

![Two curves against array voltage: the conductance, falling gently, and the incremental conductance, rising steeply; they cross at the maximum power point](../../../assets/renewable-energy/solar-photovoltaics/re03-conductance.svg)

*Figure 4. Conductance and incremental conductance of the array; they are equal at the maximum.*

At the maximum the slope of the power curve is zero. With $$P = V I$$:

$$
\frac{dP}{dV} = I + V\,\frac{dI}{dV} = 0
$$

$$
\Longrightarrow
$$

$$
-\frac{dI}{dV} = \frac{I}{V}
$$

Left of the maximum the incremental conductance $$-dI/dV$$ is smaller than the conductance $$I/V$$, and the voltage must rise; right of it the reverse. This is the same condition, read from the same two samples. With a fixed step the two are one algorithm: at the step of the design the lab finds them taking the same decisions, sample for sample, and straying as far under a passing cloud.

What the conductance form offers a designer is a quantity that falls to zero at the maximum, on which a step that shrinks, or a pause, can be built.

## A hill that is not the highest

![A plot of array power against voltage: the dashed curve of the unshaded array, and the solid curve of the shaded array with its largest maximum near 500 volts and a lower one near 610 volts, where a marker shows the tracker resting](../../../assets/renewable-energy/solar-photovoltaics/re03-shade.svg)

*Figure 5. One module of each string in shade: the tracker comes from open circuit and rests on the lower maximum.*

Both trackers climb the hill they stand on. With one module of each string in shade the curve has the two maxima of [Modules, strings and shade](pv-modules-strings-and-partial-shading.md), and a tracker that comes from open circuit meets the lower one first. It rests at 615 V and leaves 2.95 kW unused.

Only a look at the whole curve, a sweep of the voltage from time to time, finds the higher hill.

## The step: too small or too large

![Two plots: above, the array voltage against time while the irradiance rises, wandering away from the dashed voltage of the true maximum and back; below, on logarithmic axes against the step, a falling line for the time from open circuit and a rising line for the steady loss](../../../assets/renewable-energy/solar-photovoltaics/re03-step.svg)

*Figure 6. The tracker while the cloud of the synthetic day goes, and what the step costs. On the AIPE website the size of the step can be changed.*

While the light changes, the power changes whatever the tracker does. Under a rising irradiance every step seems to help, so the tracker keeps its direction until the curve itself pushes back.

With steps of 1 V it strays by up to 111.6 V while the cloud uncovers the array; with the 4 V of the design by 21.0 V. How far depends on where in its oscillation the edge finds it; these are the worst of five starts.

A large step is fooled less, but it wastes power all day. The step of a design sits between the two, and ripple and noise, which this model leaves out, set a lower bound of their own.

## Worked example

The array of the course plant at standard test conditions on its boost converter. Every value is assumed.

1. The maximum of 8.84 kW lies at 533 V. On the 800 V bus that is a duty cycle of 0.333.
2. From open circuit, 675 V, the tracker steps down by 4 V every 50 ms and first turns round after 1.80 s.
3. From then on it visits 531 V, 535 V and 539 V and gives away 2.4 W on average.
4. With steps of 32 V it would give away 195.9 W.
5. With one module of each string in shade, as in Figure 5, it rests at 5.40 kW, where 8.35 kW are on offer.

These are results of a simulation of an idealised tracker on an assumed array, not a measurement.

## Try it

```sh
python labs/renewable-energy/re_mppt_tracking.py
python labs/renewable-energy/re_mppt_tracking.py --step 1
python labs/renewable-energy/re_mppt_tracking.py --step 32
```

The script needs only Python. It takes the array, the tracking period and the cloud from `plant_design.py` and the shaded string from the lab of the lesson before.

Predict first: with steps of 32 V, does the tracker still rest on the lower hill under shade?

## Check yourself

1. The bus is at 800 V and the array is to work at 480 V. Which duty cycle does the ideal boost converter need?
2. In steady light the tracker has just raised the voltage and the power fell. What does perturb and observe do next, and why?
3. An array works at 500 V and 10 A. A step of +5 V changes the current by −0.2 A. Is it left or right of the maximum?
4. The step of a tracker is halved. What happens to the power it gives away in steady state, and to the time it needs from open circuit?
5. The irradiance rises quickly. The tracker has raised the voltage and the power rose. May it conclude that it is moving towards the maximum?

<details><summary>Answers</summary>

1. $$d = 1 - 480/800$$ = 0.40.
2. It lowers the voltage: the power fell, so the step led away from the maximum, and the direction is reversed.
3. $$-dI/dV$$ = 0.2 A/5 V = 0.040 S, and $$I/V$$ = 10 A/500 V = 0.020 S. The incremental conductance is the larger: right of the maximum. Check: 505 V × 9.8 A = 4949 W, less than 5000 W.
4. The power given away falls to about a quarter, because it goes roughly with the square of the step. The time doubles.
5. No. The power would have risen without the step. The tracker cannot tell the effect of its step from the effect of the light, and it may be walking away from the maximum.

</details>

## Where AIPE uses this

No AIPE tool simulates a tracker yet; the lab is the reference for these numbers. The reference lesson [Solar PV fundamentals](solar-pv-fundamentals.md) has a first perturb and observe on one module (`pv_model.py --mppt`). This lab puts the array of the plant behind its converter and adds the cloud and the shade.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- MIT EC.S07 — Photovoltaic Solar Energy Systems (Fall 2004), https://ocw.mit.edu/courses/ec-s07-photovoltaic-solar-energy-systems-fall-2004/
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Modules, strings and shade](pv-modules-strings-and-partial-shading.md). Next: [Sun on the array: resource, temperature and yield](solar-resource-and-array-yield.md). This lesson builds on [The boost converter: a higher voltage from a lower one](../../power-electronics/dc-dc-conversion/boost-converter-fundamentals.md).
