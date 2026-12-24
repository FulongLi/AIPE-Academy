# More from the same DC bus: third-harmonic injection and space-vector modulation

> Module: `pe.inverters` · Three-phase inverter and modulation, lesson 3 of 5 · Level: undergraduate · Suggested time: 40 minutes · Lab: `labs/power-electronics/inverter_zero_sequence.py`

Sine-triangle PWM stops at 78.5 % of the six-step fundamental. A signal that the load never sees recovers more than half of the rest.

## What you will be able to do

- Explain why a signal added to all three references changes no line voltage.
- State the new linear limit and the DC-link voltage an operating point then needs.
- Show that carrier-based injection and space-vector modulation give the same switching pattern.

## The key picture

![A plain sinusoidal reference of amplitude 1.08 leaves the carrier range near its peaks; with a third harmonic added the flattened reference stays inside](../../../assets/power-electronics/three-phase-inverter/l3-references.svg)

*Figure 1. The same fundamental with and without one-sixth third harmonic, at $$M$$ = 1.08.*

## A common signal cancels between the legs

![The references of legs a and b with injection are both distorted, but their difference is the same pure sinusoid as without injection](../../../assets/power-electronics/three-phase-inverter/l3-line-unchanged.svg)

*Figure 2. Two distorted references, one undistorted difference.*

Add the same signal $$z(t)$$ to all three references: $$m_x = M\cos(\theta - \theta_x) + z$$. Every pole voltage changes by $$z\,V_{dc}/2$$.

Every line voltage is a difference of two pole voltages, so $$z$$ drops out. The star point of the load is not connected, so this **zero-sequence** voltage only shifts the star point and drives no current.

## Two common choices

![The injected signal over one period: a sinusoid at three times the fundamental frequency and a nearly triangular wave at three times the fundamental frequency](../../../assets/power-electronics/three-phase-inverter/l3-zero-sequence.svg)

*Figure 3. Third-harmonic injection and the min-max signal, for $$M$$ = 1.*

A useful $$z$$ pulls the peaks of all three references down. The symmetric signals used here therefore repeat three times per period:

$$
z_{thi} = -\frac{M}{6}\cos 3\theta, \qquad z_{mm} = -\frac{\max(m_a, m_b, m_c) + \min(m_a, m_b, m_c)}{2}
$$

Both lower the peak of the reference from $$M$$ to $$\tfrac{\sqrt 3}{2}M$$, now at ±30° instead of 0°. The reference then stays inside the carrier up to

$$
M_{max} = \frac{2}{\sqrt 3} \approx 1.155, \qquad V_{ll,1,max} = \frac{V_{dc}}{\sqrt 2}
$$

That is 15.5 % more voltage from the same DC link, or the same voltage from a lower one.

## The vector view

![The hexagon of the six active vectors with the circle reached by sine-triangle PWM and the larger circle that touches the hexagon sides](../../../assets/power-electronics/three-phase-inverter/l3-hexagon-limits.svg)

*Figure 4. How far a rotating voltage vector can reach.*

In the plane of lesson 1 a balanced three-phase voltage is a vector of constant length that rotates. Averaged over a carrier period, the bridge can produce any vector inside the hexagon.

A circle fits inside the hexagon up to the radius $$V_{dc}/\sqrt 3$$, which is the limit just found. Sine-triangle PWM only reaches $$V_{dc}/2$$: it wastes the space between the two circles.

## Space-vector modulation is the same thing

![One carrier period: three references cross the carrier one after the other and produce the state sequence 000, 100, 110, 111, 110, 100, 000](../../../assets/power-electronics/three-phase-inverter/l3-dwell-times.svg)

*Figure 5. One carrier period at $$\theta$$ = 20° with min-max injection.*

Space-vector modulation builds the wanted vector from the two active vectors next to it. Let $$\gamma$$ be the angle from the first of the two, in the direction of rotation; between 0° and 60° these are 100 and 110. Their shares $$d_1$$ and $$d_2$$ of the carrier period are

$$
d_1 = \frac{\sqrt 3}{2}M\sin(60^\circ - \gamma), \qquad d_2 = \frac{\sqrt 3}{2}M\sin\gamma, \qquad d_0 = 1 - d_1 - d_2
$$

The remaining time $$d_0$$ goes to the zero vectors. Splitting it equally between 000 and 111 gives exactly the pattern of the min-max injection, as Figure 5 shows. The two methods are one modulator described in two ways.

## Worked example

The 10 kW point of lesson 2 needs a bridge phase voltage of 334.7 V peak.

1. With $$V_{dc}$$ = 800 V, $$M$$ = 0.837 for every scheme. With injection the reference peak is only 0.866 × 0.837 = 0.725.
2. Smallest DC link for this point: 2 × 334.7 = 669.5 V with sine-triangle PWM, and $$\sqrt 3$$ × 334.7 = 579.8 V with injection.
3. Suppose the DC link sags to 620 V. Then $$M$$ = 334.7/310 = 1.080. Sine-triangle PWM is out of its linear range. With injection the reference peak is 0.935 and the point is still reached.
4. Line-voltage limit at 800 V: 489.9 V without and 565.7 V with injection.
5. Dwell times at 800 V and $$\gamma$$ = 20°: $$d_1$$ = 0.466, $$d_2$$ = 0.248, $$d_0$$ = 0.286. The carrier comparison gives the same three values.

The lab also solves the switched circuit for the three schemes. The line-voltage fundamental is the same, 410.0 V.

The pole voltage carries a third harmonic of 55.8 V peak (injection) or 69.2 V peak (min-max) that is absent from the line voltage. At this operating point the current ripple falls from 0.74 A RMS to 0.66 A and 0.65 A.

Model results with ideal switches, not measurements.

## Try it

```sh
python labs/power-electronics/inverter_zero_sequence.py
python labs/power-electronics/inverter_zero_sequence.py --sag-v-dc 570
```

Standard-library Python. AIPE Electrical Design v0.6.0 has no modulator with injection, so the lab says that this comparison is skipped. Predict first: is the 10 kW point still reachable at 570 V?

## Check yourself

1. Any signal common to the three legs cancels in the line voltage. Why does a useful one have three times the fundamental frequency?
2. $$V_{dc}$$ = 700 V. What is the largest fundamental line-to-line RMS voltage in the linear range without and with injection?
3. The third harmonic is clearly visible in the pole voltage. Why does no third-harmonic current flow?
4. In which case would it flow?
5. $$M$$ = 1 and $$\gamma$$ = 30°. Find $$d_1$$, $$d_2$$ and $$d_0$$.

<details><summary>Answers</summary>

1. The peaks to be lowered follow each other every 60°, alternately positive and negative (a+, c−, b+, a−, c+, b−). The signal must be negative at each positive peak and positive at each negative one, so it repeats every 120°: orders 3, 9, 15, ….
2. Without: 0.612 × 700 = 429 V. With: 700/√2 = 495 V.
3. It is the same in all three legs, so it appears between the star point and the DC-link midpoint, not across the load phases.
4. If the star point were connected to the DC-link midpoint (a four-wire system), or if another zero-sequence path exists, for example two inverters in parallel on the same DC link and the same AC bus.
5. $$d_1 = d_2$$ = 0.866 × sin 30° = 0.433 and $$d_0$$ = 0.134.

</details>

## Where AIPE uses this

[AIPE Electrical Design v0.6.0](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) implements sine-triangle PWM only and says so in its limits. Its documentation notes what a space-vector variant would change: one function, the reference. This lesson's lab is that variant as a teaching model; it is not part of the AIPE tool.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- H. W. van der Broeck, H.-C. Skudelny and G. V. Stanke, "Analysis and realization of a pulsewidth modulator based on voltage space vectors", *IEEE Transactions on Industry Applications*, vol. 24, no. 1, 1988.
- J. A. Houldsworth and D. A. Grant, "The use of harmonic distortion to increase the output voltage of a three-phase PWM inverter", *IEEE Transactions on Industry Applications*, vol. IA-20, no. 5, 1984.
- D. G. Holmes and T. A. Lipo, *Pulse Width Modulation for Power Converters: Principles and Practice*, Wiley-IEEE Press, 2003.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Sine-triangle PWM](sine-triangle-pwm.md). Next: [What the switches and the DC link carry](inverter-device-and-dc-link-currents.md).
