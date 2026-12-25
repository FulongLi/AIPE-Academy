# Periodic waveforms: average, RMS and harmonics

> Module: `f.ac` · Waveforms and AC, lesson 1 of 2 · Level: beginner · Suggested time: 45 minutes · Lab: `labs/foundations/periodic_waveforms.py`

A converter makes its voltages by switching, so its waveforms are rectangles and triangles that repeat. Its average, its RMS value and the sines it is made of say what such a waveform does to a circuit.

## What you will be able to do

- Compute the average and the RMS value of rectangular, triangular and sinusoidal waveforms.
- Say which of the two numbers a filter, a resistor and a fuse respond to.
- Read a spectrum: which sinusoids a repeating waveform is made of.

## The key picture

![A voltage that is 24 V for half of each period and zero otherwise, with its average at 12 V and its RMS value at 16.97 V drawn as two horizontal lines](../../../assets/foundations/storage-and-waveforms/a3-three-numbers.svg)

*Figure 1. One waveform and two of its numbers. They answer different questions.*

## The average: what a filter keeps

![The rectangular voltage with its average: the area above the average in each pulse equals the area missing below it between the pulses](../../../assets/foundations/storage-and-waveforms/a3-average.svg)

*Figure 2. The average as the level that makes the areas equal.*

A waveform repeats with the period $$T$$; its frequency is $$f = 1/T$$. The average is the area under one period divided by the period:

$$
\bar{x} = \frac{1}{T}\int_0^{T} x\,\mathrm{d}t
$$

A rectangle that is at $$V$$ for the share $$D$$ of the period, its duty cycle, and at zero otherwise has the average $$D\,V$$. The average is what a low-pass filter lets through, and what carries power from a DC source.

## The RMS value: what heats

![Above, the rectangular voltage; below, its square with a dashed line at the average of the square, whose root is 16.97 V](../../../assets/foundations/storage-and-waveforms/a3-rms.svg)

*Figure 3. Square, average, root.*

The power in a resistor is $$v^2/R$$ at every instant, so its average follows the average of the square. The RMS value (root mean square) is the constant value that would heat the resistor equally:

$$
X_{rms} = \sqrt{\frac{1}{T}\int_0^{T} x^2\,\mathrm{d}t}
$$

For the rectangle it is $$V\sqrt{D}$$, above the average $$D\,V$$ because $$\sqrt{D}$$ is larger than $$D$$. For a sine it is the peak divided by $$\sqrt 2$$. Conductors, windings and fuses are sized by RMS current.

## Ripple and chopping

![Above, a current of 2.5 A with a small triangular ripple. Below, the same current flowing only during the first half of each period, with its average of 1.25 A and its RMS value of 1.77 A](../../../assets/foundations/storage-and-waveforms/a3-ripple.svg)

*Figure 4. The inductor current of a converter, and the part of it that one switch carries.*

A waveform is its average plus an alternating part. The square of the average and the square of the RMS value of the alternating part add:

$$
X_{rms}^2 = \bar{x}^2 + X_{ac,rms}^2
$$

A triangle of peak-to-peak value $$\Delta$$ has the RMS value $$\Delta/(2\sqrt 3)$$, so a small ripple adds almost nothing. Chopping does: a steady current $$I$$ that flows only for the share $$D$$ of the time has the average $$D\,I$$ but the RMS value $$\sqrt{D}\,I$$.

## A waveform is a sum of sines

![One period of a square wave between plus and minus 12 V, and three curves that approach it: one sine, then with the third harmonic, then with the fifth](../../../assets/foundations/storage-and-waveforms/a3-harmonic-sum.svg)

*Figure 5. Building a square wave from its first harmonics.*

Any repeating waveform is its average plus sines at the frequency $$f$$ and its whole multiples. The sine at $$f$$ is the fundamental; the others are the harmonics. For a symmetrical square wave of amplitude $$A$$ only the odd ones exist, with the peak values

$$
\hat{X}_n = \frac{4A}{n\pi}, \qquad n = 1, 3, 5, \dots
$$

Sharp edges need high harmonics. That is why a switched voltage disturbs circuits far above its switching frequency.

## Reading a spectrum

![A bar chart of the 24 V rectangle: 12 V at zero frequency, 15.3 V at the fundamental, then smaller bars at the odd multiples](../../../assets/foundations/storage-and-waveforms/a3-spectrum.svg)

*Figure 6. The rectangle of Figure 1 as a spectrum. On the AIPE website the duty cycle can be changed.*

A spectrum draws one bar per component: the average at zero frequency, then the harmonics. An inductor or a filter treats each bar separately, because it reacts differently at each frequency.

Figure 6 draws peak values. A harmonic's RMS value is its peak divided by $$\sqrt 2$$; the squares of these RMS values and of the average add up to the square of the RMS value of the waveform.

## Worked example

A voltage that is 24 V for half of every 10 μs, and a current of 2.5 A with a triangular ripple of 0.4 A peak to peak.

1. Average voltage: 24 V × 0.5 = 12 V.
2. RMS voltage: 24 V × $$\sqrt{0.5}$$ = 16.97 V. Its alternating part alone has 12 V RMS.
3. Ripple: 0.4 A/$$(2\sqrt 3)$$ = 0.115 A RMS. With the average, the current has 2.503 A RMS.
4. The same current through a switch that conducts during the 24 V part only: average 1.25 A, RMS value 1.77 A.
5. Fundamental of the voltage, at 100 kHz: 4 × 12 V/π = 15.28 V peak. Third harmonic: 5.09 V.

A calculation on ideal shapes, not a measurement.

## Try it

```sh
python labs/foundations/periodic_waveforms.py
python labs/foundations/periodic_waveforms.py --duty 0.25
python labs/foundations/periodic_waveforms.py --ripple 2.0
```

The script needs only Python. It samples each waveform, computes the average, the RMS value and the harmonics from the samples, and stops with an error if they disagree with the closed forms.

Predict first: at a duty cycle of 0.25 the rectangle is no longer symmetrical. Which harmonics appear that were absent at 0.5? With a ripple of 2 A, the switch current is no longer steady while it flows: is its RMS value still $$\sqrt{D}\,I$$?

## Check yourself

1. A voltage is 48 V for 30 % of the period and zero otherwise. What are its average and its RMS value?
2. A sine has an RMS value of 230 V. What is its peak, and what is its average over a period?
3. A current of 10 A carries a triangular ripple of 3 A peak to peak. What is its RMS value?
4. A switch carries 10 A for 20 % of the time. What are the average and the RMS value of its current?
5. A square wave of ±100 V at 20 kHz: at which frequencies are its first three components, and how large are they?

<details><summary>Answers</summary>

1. Average: 0.3 × 48 V = 14.4 V. RMS: 48 V × $$\sqrt{0.3}$$ = 26.3 V.
2. Peak: 230 V × $$\sqrt 2$$ = 325 V. The average over a full period is zero.
3. Ripple: 3 A/$$(2\sqrt 3)$$ = 0.87 A RMS. Total: $$\sqrt{10^2 + 0.87^2}$$ = 10.04 A.
4. Average: 0.2 × 10 A = 2 A. RMS: $$\sqrt{0.2}$$ × 10 A = 4.47 A.
5. At 20 kHz, 60 kHz and 100 kHz, with peaks of 4 × 100 V/π = 127 V, 42 V and 25 V.

</details>

## Where AIPE uses this

The switch-node voltage and the inductor current of [the switching cell](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.md) are the rectangle and the triangle of this lesson. Average and RMS currents of each switch position are what [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) reports as component stress, and the spectrum returns in [Sine-triangle PWM](../../power-electronics/ac-dc-and-dc-ac/sine-triangle-pwm.md). The lab of this lesson uses no AIPE tool.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. Agarwal and J. H. Lang, *Foundations of Analog and Digital Electronic Circuits*, Morgan Kaufmann, 2005: the chapter on sinusoidal steady state and power.
- A. V. Oppenheim and A. S. Willsky, *Signals and Systems*, 2nd edition, Prentice Hall, 1997: the chapter on Fourier series of periodic signals.
- MIT 6.002 — Circuits and Electronics (Spring 2007), https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/
- MIT 6.003 — Signals and Systems (Fall 2011), https://ocw.mit.edu/courses/6-003-signals-and-systems-fall-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Capacitors, inductors and RC/RL transients](capacitors-inductors-and-rc-rl-transients.md). Next: [Phasors, impedance and AC power](phasors-impedance-and-ac-power.md).
