# What the switches and the DC link carry

> Module: `pe.inverters` · Three-phase inverter and modulation, lesson 4 of 4 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/inverter_currents.py`

A device is not chosen on the output current but on the share of it that the device itself conducts. This lesson finds that share, for the switches, their diodes and the DC-link capacitor.

## What you will be able to do

- Decide from leg state and current direction whether a switch or a diode conducts.
- Compute average and RMS current of switch and diode, and the RMS current of the DC-link capacitor.
- Turn these currents into the voltage, current and loss figures a device is selected on.

## The key picture

![The phase current over one period and the part of it carried by the upper position of leg a: the switch while the current is positive, the diode while it is negative](../../../assets/power-electronics/three-phase-inverter/l4-who-conducts.svg)

*Figure 1. Phase current (dashed) and what the upper position of leg a carries, averaged over each carrier period, at the 10 kW point. On the AIPE website the angle by which the current lags can be changed.*

## The current direction decides

![Four cases of one leg: current out and leg high, the upper switch conducts; current out and leg low, the lower diode; current in and leg high, the upper diode; current in and leg low, the lower switch](../../../assets/power-electronics/three-phase-inverter/l4-commutation.svg)

*Figure 2. Each position holds a switch (S) and an anti-parallel diode (D).*

The inductor keeps the phase current flowing whatever the leg does. While $$i_a > 0$$ the current alternates between the upper switch S1 and the lower diode D2.

While $$i_a < 0$$ it alternates between the lower switch S2 and the upper diode D1. The upper position is on for the duty cycle $$d = (1 + m_a)/2$$ of lesson 2, so averaged over a carrier period it carries $$d \cdot i_a$$.

## Average and RMS in closed form

![Average and RMS current of switch and diode against the product of modulation index and displacement factor, with the 10 kW point marked](../../../assets/power-electronics/three-phase-inverter/l4-currents-vs-mcos.svg)

*Figure 3. Device currents relative to the peak phase current $$\hat I$$.*

Averaging $$d \cdot i_a$$, and $$d \cdot i_a^2$$ for the RMS value, over the half period with positive current gives the switch; the other half gives the diode:

$$
I_{S,avg} = \hat I\left(\frac{1}{2\pi} + \frac{M\cos\varphi}{8}\right), \qquad
I_{S,rms} = \hat I\sqrt{\frac18 + \frac{M\cos\varphi}{3\pi}}
$$

For the diode the sign in front of $$M\cos\varphi$$ is negative. Here $$\varphi$$ is the angle between the current and the fundamental voltage **at the bridge terminals**, not at the source behind the inductor.

The whole position always carries $$\hat I/2$$ RMS; $$M\cos\varphi$$ only decides how switch and diode share it. In rectifier operation the product is negative and the diode takes the larger part. The formulas assume sinusoidal references; with the injection of lesson 3 the split changes only in the third digit.

## The DC link sees pulses

![The bridge input current over four carrier periods jumps between zero, one phase current and the sum of two, around an average of 12.5 A](../../../assets/power-electronics/three-phase-inverter/l4-dc-link-current.svg)

*Figure 4. Current drawn from the DC link, $$i_{dc} = s_a i_a + s_b i_b + s_c i_c$$.*

Each leg connects its phase current to the positive rail while its upper position is on. The sum is a train of pulses. Its average carries the power:

$$
I_{dc} = \frac{P}{V_{dc}} = \frac34\,M\,\hat I\cos\varphi
$$

Everything else alternates at the switching frequency and above. The model lets the capacitor next to the bridge supply all of it, and the source only the average.

## The capacitor current

![Capacitor RMS current divided by phase RMS current against modulation index, for three displacement factors](../../../assets/power-electronics/three-phase-inverter/l4-capacitor-rms.svg)

*Figure 5. The closed form of Kolar and Round for continuous modulation.*

The RMS value of that alternating part is the current rating of the DC-link capacitor:

$$
I_{C,rms} = I_{rms}\sqrt{2M\left[\frac{\sqrt 3}{4\pi} + \cos^2\varphi\left(\frac{\sqrt 3}{\pi} - \frac{9M}{16}\right)\right]}
$$

with $$I_{rms}$$ the phase RMS current. It never exceeds about 0.65 $$I_{rms}$$. At unity displacement factor the maximum lies near $$M$$ = 0.6, not at full voltage; at lower displacement factor it moves to higher $$M$$.

With the ripple of the phase currents neglected it does not depend on the switching frequency. The frequency only sets the capacitance needed for a given voltage ripple.

## Worked example

The operating point of the lessons before: $$\hat I$$ = 22.68 A and $$M$$ = 0.837.

1. At the bridge the displacement factor is the source power factor times $$E/\hat U$$, 0.878: the inductor takes no active power, so both ends carry the same power at the same current. It is a little below the value at the source. With the angle at the bridge, $$M\cos\varphi$$ = 0.735.
2. Switch: $$I_{S,avg}$$ = 5.69 A and $$I_{S,rms}$$ = 10.22 A.
3. Diode: $$I_{D,avg}$$ = 1.53 A and $$I_{D,rms}$$ = 4.92 A.
4. DC link: $$I_{dc} = P/V_{dc}$$ = 12.5 A; capacitor $$I_{C,rms}$$ = 9.28 A.

The switched model, which includes the ripple, agrees with these closed forms to a fraction of a percent; the lab prints both. Where ngspice is installed, the lab also runs the same circuit there; that run confirms the switched model on every quantity it compares: phase, position and DC-link currents.

What the device is chosen on:

- Voltage: each position blocks the full DC-link voltage plus switching overshoot. This is why 1200 V devices are usual on this link.
- Peak current: 23.8 A with ripple.
- Conduction loss, with the MOSFET gated on for both current directions and an **assumed** on-resistance of 0.040 Ω, the cold value of the device lessons. The position RMS current with ripple is 11.35 A, so 0.040 × 11.35² = 5.2 W.

Switching loss comes on top and is not covered here. These are model results, not measurements, and the device parameter describes no product.

## Try it

```sh
python labs/power-electronics/inverter_currents.py
python labs/power-electronics/inverter_currents.py --no-ngspice --power-factor 0.5
python labs/power-electronics/inverter_currents.py --no-ngspice --scheme svm
```

The analytical part needs only Python. With AIPE Electrical Design installed the script compares itself with that package; with ngspice installed it also runs the circuit, which takes a few seconds.

Otherwise it reports which part was skipped and why. Predict first: at power factor 0.5, does the diode carry more or less?

## Check yourself

1. $$i_a < 0$$ and the leg is high. Which device conducts?
2. $$\hat I$$ = 30 A and $$M\cos\varphi$$ = 0.5. Find the average and RMS current of the switch.
3. The same inverter now works as a rectifier with $$M\cos\varphi$$ = −0.735. What changes for switch and diode?
4. A colleague inserts the grid power factor into the formulas. When is that a good approximation, and when not?
5. The switching frequency is doubled. What happens to the capacitor RMS current?

<details><summary>Answers</summary>

1. The upper diode D1: the current flows from the phase into the positive rail.
2. $$I_{S,avg}$$ = 30 × (0.159 + 0.0625) = 6.65 A. $$I_{S,rms}$$ = 30 × √(0.125 + 0.0531) = 12.7 A.
3. They exchange roles: the diode now carries 5.69 A average and 10.22 A RMS, the switch 1.53 A and 4.92 A.
4. Good when the inductor voltage is small against the source voltage, as here (0.878 against 0.9). Poor with a large filter reactance, or at low power factor, where the cosine is more sensitive to the same small angle shift.
5. Nothing, to first order: the closed form contains no frequency. Only the voltage ripple on a given capacitor falls.

</details>

## Where AIPE uses this

These currents are what [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) writes into its Component Stress documents: for every switch position, inductor and the DC-link capacitor, the waveforms and their average, RMS and peak values. The AIPE semiconductor database, magnetics design and thermal design tools read those documents to select parts. The lab compares its numbers with that package.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- J. W. Kolar and S. D. Round, "Analytical calculation of the RMS current stress on the DC-link capacitor of voltage-PWM converter systems", *IEE Proceedings - Electric Power Applications*, vol. 153, no. 4, 2006: the capacitor formula.
- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Third-harmonic injection and space-vector modulation](third-harmonic-injection-and-svm.md). Next module: [Estimating conduction and switching loss](../losses-and-thermal/conduction-and-switching-loss-estimation.md).
