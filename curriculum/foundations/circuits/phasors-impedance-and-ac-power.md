# Phasors, impedance and AC power

> Module: `f.ac` · Waveforms and AC, lesson 2 of 2 · Level: beginner · Suggested time: 50 minutes · Lab: `labs/foundations/phasors_ac_power.py`

In a circuit driven by one sine, every voltage and every current is a sine of the same frequency. Only two things can differ between them, a size and a shift in time, and an arrow holds both.

## What you will be able to do

- Replace a sinusoidal voltage or current by a phasor, and add phasors.
- Use the impedance of a resistor, an inductor and a capacitor to solve a sinusoidal circuit.
- Separate active, reactive and apparent power, and compute a power factor.

## The key picture

![Left, a voltage arrow and a current arrow turned 25.8 degrees behind it; right, the two sine waves they stand for, the current reaching its peak 1.44 milliseconds after the voltage](../../../assets/foundations/storage-and-waveforms/a4-wave-and-arrow.svg)

*Figure 1. Two sines of one frequency, and the two arrows that stand for them.*

## A sine is a rotating arrow

![An arrow in a circle, turned 50 degrees, and a sine wave; a dotted line joins the tip of the arrow to the point of the wave at the same angle](../../../assets/foundations/storage-and-waveforms/a4-rotating.svg)

*Figure 2. The height of the tip of a turning arrow, drawn against the angle.*

Let an arrow of length $$\hat{X}$$ turn anticlockwise at a constant rate, once per period. The height of its tip traces a sine:

$$
x(t) = \hat{X}\,\sin(\omega t + \varphi), \qquad \omega = 2\pi f
$$

All arrows of a circuit turn together, so their lengths and the angles between them stay fixed. A phasor is the arrow frozen at one instant: a length and an angle. By convention its length is then given as the RMS value, the peak divided by $$\sqrt 2$$.

## Impedance

![Three panels with a current arrow and a voltage arrow: in line for a resistor, the voltage a quarter turn ahead for an inductor, a quarter turn behind for a capacitor](../../../assets/foundations/storage-and-waveforms/a4-impedance.svg)

*Figure 3. What each element does to the two arrows.*

For a resistor voltage and current are in step. For an inductor, $$v = L\,\mathrm{d}i/\mathrm{d}t$$ makes the voltage largest where the current changes fastest, a quarter period before the peak of the current. Both statements fit one law with a complex number $$Z$$, the impedance:

$$
\underline{V} = Z\,\underline{I}, \qquad Z_R = R, \quad Z_L = j\omega L, \quad Z_C = \frac{1}{j\omega C}
$$

The factor $$j$$ turns an arrow a quarter turn forward, and dividing by $$j$$ turns it a quarter turn back: the voltage of a capacitor is behind its current. The magnitudes $$\omega L$$ and $$1/(\omega C)$$ are reactances, in ohms, and they depend on frequency.

## Adding voltages

![Left, the source voltage, the current and the voltage at the converter end of the inductor; right, the tips enlarged: a short arrow of 12.6 V at a right angle to the current joins the two voltage tips](../../../assets/foundations/storage-and-waveforms/a4-adding.svg)

*Figure 4. Kirchhoff's voltage law with arrows. On the AIPE website the angle by which the current lags can be changed.*

Kirchhoff's laws hold for phasors as they hold for DC values, but the sums are sums of arrows. Impedances in series add in the same way, real parts and imaginary parts separately. Two voltages that are not in phase add up to less than the sum of their sizes.

## Power swings

![The product of voltage and current of one phase over a period: a sine at twice the frequency around its average of 3333 W, dipping below zero twice](../../../assets/foundations/storage-and-waveforms/a4-power-wave.svg)

*Figure 5. Instantaneous power of one phase.*

The product of two sines of the same frequency swings at twice that frequency around an average. With the RMS values $$V$$ and $$I$$ and the angle $$\varphi$$ by which the current lags the voltage:

$$
P = V\,I\cos\varphi
$$

This average is the active power, in watts. Where the product is negative, energy flows backwards for a moment.

## Active, reactive, apparent

![A right triangle with the active power of 3333 W as the base, the reactive power of 1614 var as the height and the apparent power of 3704 VA as the long side; a taller dashed triangle for the converter end of the inductor](../../../assets/foundations/storage-and-waveforms/a4-power-triangle.svg)

*Figure 6. The power triangle of one phase of the example.*

The part of the current that is in phase with the voltage carries the active power. The part a quarter turn away carries energy back and forth and averages to nothing; its size times the voltage is the reactive power, in var:

$$
Q = V\,I\sin\varphi, \qquad S = V\,I = \sqrt{P^2 + Q^2}
$$

The apparent power $$S$$, in VA, is what the conductors and the source must be sized for. The power factor $$P/S$$ says how much of it does work. With $$\varphi$$ counted as a lag, an inductor takes reactive power, $$Q = \omega L\,I^2$$, and no active power; a capacitor supplies reactive power, and its $$Q$$ is negative.

## Worked example

One phase of a three-phase source of 400 V between lines at 50 Hz, which receives 10 kW in all at a power factor of 0.9, through 2.5 mH in each phase. The inductor joins a converter, with the phase voltage $$\underline{U}$$, to the source, with the phase voltage $$\underline{E}$$; the current flows from the converter into the source and lags $$\underline{E}$$. All values are RMS values.

1. Phase voltage, from one line to the neutral point, is the voltage between lines divided by $$\sqrt 3$$: $$E$$ = 400 V/$$\sqrt 3$$ = 230.9 V.
2. Each phase receives its equal share, 3333 W. Current: $$P/(E\cos\varphi)$$ with this share is 16.04 A, lagging by the angle whose cosine is the power factor, 25.8°.
3. Inductor: $$\omega L\,I$$ = 12.6 V, at a right angle to the current.
4. Voltage at the converter end: $$\underline{U} = \underline{E} + j\omega L\,\underline{I}$$, which is 236.7 V.
5. Reactive and apparent power of the phase at the source: 1614 var and 3704 VA.
6. The inductor takes 202 var more, so the power factor at the converter end is 0.878.

A calculation on ideal elements, not a measurement.

## Try it

```sh
python labs/foundations/phasors_ac_power.py
python labs/foundations/phasors_ac_power.py --power-factor 1.0
python labs/foundations/phasors_ac_power.py --inductance 10e-3
```

The script needs only Python. It also multiplies the two waveforms sample by sample and checks that their average is the active power of the phasors. Predict first: at a power factor of 1, is the voltage at the converter end still larger than at the source?

## Check yourself

1. A voltage has a peak of 325 V and reaches it 2 ms after the reference at 50 Hz. Write it as a phasor.
2. What is the impedance of 10 mH at 50 Hz and at 10 kHz?
3. A resistor of 8 Ω is in series with an inductive reactance of 6 Ω on 230 V. Find the current and its angle.
4. A load takes 16 A from 230 V at a power factor of 0.8. Find $$P$$, $$Q$$ and $$S$$.
5. Why does a grid operator care about the power factor of a load that pays for its active energy anyway?

<details><summary>Answers</summary>

1. RMS value 325 V/$$\sqrt 2$$ = 230 V. At 50 Hz, 2 ms is a tenth of the period, 36°, and later means lagging: 230 V at −36°.
2. $$\omega L$$ = 2π × 50 Hz × 10 mH = 3.14 Ω, and 628 Ω at 10 kHz, both as $$j\omega L$$.
3. $$\lvert Z \rvert = \sqrt{8^2 + 6^2}$$ = 10 Ω, so 23 A. The current lags by $$\arctan(6/8)$$ = 36.9°.
4. $$S$$ = 230 V × 16 A = 3680 VA. $$P$$ = 0.8 × 3680 = 2944 W. $$Q$$ = 0.6 × 3680 = 2208 var.
5. The lines carry the whole current, including the part that does no work. That part still causes loss and voltage drop in the grid and takes up capacity.

</details>

## Where AIPE uses this

The worked example is one phase of the inverter that the later modules build: its voltage of 236.7 V RMS at the converter end of the inductor is the 334.7 V peak that [Sine-triangle PWM](../../power-electronics/ac-dc-and-dc-ac/sine-triangle-pwm.md) asks of the bridge, and 0.878, the power factor there, is what is called the displacement factor in [What the switches and the DC link carry](../../power-electronics/ac-dc-and-dc-ac/inverter-device-and-dc-link-currents.md). [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) solves the same phasor circuit for that inverter; the lab of this lesson does not use it.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. Agarwal and J. H. Lang, *Foundations of Analog and Digital Electronic Circuits*, Morgan Kaufmann, 2005: the chapters on sinusoidal steady state, impedance and power.
- J. W. Nilsson and S. A. Riedel, *Electric Circuits*, 11th edition, Pearson, 2019: the chapters on sinusoidal steady-state analysis and power calculations.
- MIT 6.002 — Circuits and Electronics (Spring 2007), https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/
- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Periodic waveforms: average, RMS and harmonics](periodic-waveforms-average-rms-and-harmonics.md). Next: [The switching cell: buck, boost and the half-bridge](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.md).
