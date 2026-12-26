# Transfer functions and Bode plots

> Module: `f.signals` · Signals and feedback, lesson 1 · Level: undergraduate · Suggested time: 60 minutes · Lab: `labs/foundations/transfer_functions.py`

Put a sine into a circuit of resistors, capacitors and inductors, and a sine of the same frequency comes out. A transfer function says, for every frequency at once, how much smaller and how much later.

## What you will be able to do

- Write the transfer function of a simple circuit with the variable $$s$$, and find its poles and zeros.
- Sketch gain in decibels and phase in degrees against frequency from corner frequencies, slopes and a quality factor.
- Say how much of a given frequency an LC filter lets through.

## The key picture

![Two sine curves of the same frequency over two periods: the input with a peak of 1 V, and the output, smaller and shifted to the right](../../../assets/foundations/signals-and-feedback/s1-sine.svg)

*Figure 1. An RC low-pass of 4.8 Ω and 100 μF at 332 Hz. For 1 V at the input the output is 0.71 V, and it comes 45° later.*

## From jω to s

![Left: two crosses on the negative real axis of a plane. Right: two decaying exponential curves, the faster one belonging to the cross farther left](../../../assets/foundations/signals-and-feedback/s1-pole.svg)

*Figure 2. The pole of the RC low-pass for two resistances, and the decay it stands for.*

The lesson on phasors gave a capacitor the impedance $$1/(j\omega C)$$, with $$\omega = 2\pi f$$ the angular frequency in rad/s. Write $$s$$ for $$j\omega$$. The RC low-pass is a voltage divider, and the ratio of its output to its input is its transfer function:

$$
H(s) = \frac{1/(sC)}{R + 1/(sC)} = \frac{1}{1 + sRC}
$$

The capacitor law $$i = C\,\mathrm{d}v/\mathrm{d}t$$ holds for any waveform, and taking a derivative becomes a multiplication by $$s$$: $$H(s)$$ is the differential equation of the circuit written as algebra. For a sine put $$s = j\omega$$, and the size of $$H$$ is the ratio of the amplitudes and its angle the phase shift.

In general $$s$$ may be any complex number, and the signal it stands for is $$e^{st}$$: a steady sine for $$s = j\omega$$ on the imaginary axis, a decaying exponential for $$s$$ on the negative real axis. A value of $$s$$ that makes the denominator zero is a pole. Here it lies at $$s = -1/(RC)$$, and the step response of the lesson on transients decays as $$e^{-t/RC}$$: a pole is the decay rate of the circuit's own transient.

## Decibels and logarithmic axes

![The same gain curve twice: on linear axes it hugs the two axes, on logarithmic axes in decibels it is flat and then falls in a straight line](../../../assets/foundations/signals-and-feedback/s1-decibels.svg)

*Figure 3. The gain of the same RC low-pass, drawn twice.*

Gains and frequencies span many powers of ten, which linear axes squeeze into a corner. So the frequency axis is made logarithmic, with equal steps for equal ratios; a factor of ten is called a decade. The gain is given in decibels:

$$
G_{\mathrm{dB}} = 20\,\log_{10}\lvert H \rvert
$$

The factor 20 belongs to ratios of voltages or currents. Worth knowing: a ratio of 10 is 20 dB, 100 is 40 dB, 2 is 6.0 dB, and $$1/\sqrt{2}$$ is −3.0 dB. Multiplying gains adds their decibels; a gain below 1 is negative.

## The Bode plot of one pole

![Gain and phase of an RC low-pass over a logarithmic frequency axis, each with its straight-line asymptotes dashed and a dot at the corner frequency](../../../assets/foundations/signals-and-feedback/s1-corner.svg)

*Figure 4. Gain and phase of the RC low-pass; on the AIPE website the resistance can be changed.*

Gain and phase drawn this way are a Bode plot. The size of $$1/(1 + j\omega RC)$$ is close to 1 while $$\omega RC$$ is small and close to $$1/(\omega RC)$$ once it is large: flat, then falling by 20 dB per decade. The two straight lines meet at the corner frequency

$$
f_c = \frac{1}{2\pi RC}
$$

which is 332 Hz here. At the corner the exact curve lies 3.0 dB below the lines, its largest distance from them. The phase goes from 0° to −90° and is −45° at the corner; a straight line from $$f_c/10$$ to $$10 f_c$$ is never more than 5.7° away from it.

## Two poles

![Gain and phase of an LC filter with its load: a peak near 1.3 kHz with a dot at the resonant frequency, then a straight fall along a dashed line, and a phase that turns from 0 to minus 180 degrees](../../../assets/foundations/signals-and-feedback/s1-damping.svg)

*Figure 5. The output filter of the small converter, 150 μH and 100 μF, with a load of 4.8 Ω; on the AIPE website the load can be changed.*

The output filter of the small converter is again a voltage divider, with $$sL$$ above and the capacitor in parallel with the load $$R$$ below:

$$
H(s) = \frac{1}{1 + s\,\dfrac{L}{R} + s^2 LC}
$$

The denominator is zero for two values of $$s$$: two poles. Far above them the term with $$s^2$$ rules, so the gain falls by 40 dB per decade and the phase ends at −180°. In between stands the resonance of the lesson [RLC circuits and resonance](../circuits/rlc-circuits-and-resonance.md), with its natural frequency $$f_0$$, here called the resonant frequency, and its quality factor:

$$
f_0 = \frac{1}{2\pi\sqrt{LC}}, \qquad Q = R\,\sqrt{\frac{C}{L}}
$$

At $$f_0$$ the gain is exactly $$Q$$. The peak lies slightly below $$f_0$$ and slightly above $$Q$$; for $$Q$$ below $$1/\sqrt{2}$$ there is none. A light load means little damping and a high peak.

## A zero does the opposite of a pole

![Gain and phase of the LC filter with an ideal capacitor and with a series resistance: above about 80 kHz the second gain curve falls half as steeply and its phase climbs back to minus 90 degrees](../../../assets/foundations/signals-and-feedback/s1-zero.svg)

*Figure 6. The same filter with an ideal capacitor, and with 20 mΩ in series with it (assumed, describes no product).*

A real capacitor has a small resistance $$r$$ in series, its equivalent series resistance. Its impedance becomes $$r + 1/(sC)$$, and the numerator of $$H(s)$$ gains the factor $$1 + s\,rC$$, while the denominator hardly changes. A value of $$s$$ that makes the numerator zero is a zero, and its corner frequency is

$$
f_z = \frac{1}{2\pi rC}
$$

Above it this factor rises by 20 dB per decade and adds up to 90° of phase: it undoes one of the two poles. A transfer function is a product of such factors, so their decibels and their degrees add, and each corner bends the slope by 20 dB per decade.

## Worked example

The output filter of the small converter: 150 μH, 100 μF and a load of 4.8 Ω. Its input is a rectangle of 24 V at 100 kHz with a duty cycle of 0.5.

1. Resonant frequency: $$f_0 = 1/(2\pi\sqrt{LC})$$ = 1.30 kHz.
2. Quality factor: $$Q = R\sqrt{C/L}$$ = 3.92. That is the gain at $$f_0$$, 11.9 dB.
3. The rectangle holds a sine at the switching frequency, its fundamental. For a high level $$V$$ and a duty cycle $$D$$ its peak is $$(2V/\pi)\sin(\pi D)$$ = 15.28 V.
4. At 100 kHz the gain of the filter is −75.4 dB. Of the fundamental, a peak of 2.58 mV is left at the output.
5. With 20 mΩ in series with the capacitor the zero stands at 79.6 kHz. The gain at 100 kHz rises to −71.4 dB, and a peak of 4.13 mV is left.

Stepped in time by the lab, the same circuits give the same amplitudes and phases. A calculation on ideal elements, not a measurement.

## Try it

```sh
python labs/foundations/transfer_functions.py
python labs/foundations/transfer_functions.py --resistance 9.6
python labs/foundations/transfer_functions.py --esr 0.05
```

The numbers of this lesson stand under `one_pole`, `two_poles`, `zero` and `switching`, the comparison with the stepped circuits under `time_domain`.

Predict first, then run the second command: what does twice the load resistance do to the resonant frequency, the quality factor and the gain at 100 kHz?

## Check yourself

1. A gain is 0.05. What is it in decibels?
2. An RC low-pass has 1 kΩ and 10 nF. Where is its corner frequency? What are its gain and phase at ten times that frequency?
3. A filter has 10 μH and 47 μF and a load of 1 Ω. What are its resonant frequency and its quality factor?
4. By how much does that filter attenuate 500 kHz, read from the asymptote?
5. Why does the series resistance of the capacitor make an LC filter worse at high frequencies?

<details><summary>Answers</summary>

1. $$20\log_{10} 0.05$$ = −26.0 dB.
2. $$f_c = 1/(2\pi RC)$$ = 15.9 kHz. At 159 kHz the asymptote gives −20 dB and the phase is close to −90° (exactly −84.3°).
3. $$f_0 = 1/(2\pi\sqrt{LC})$$ = 7.34 kHz and $$Q = R\sqrt{C/L}$$ = 2.17.
4. Above $$f_0$$ the gain falls by 40 dB per decade: $$-40\log_{10}(500/7.34)$$ = −73.3 dB.
5. Above the zero the capacitor looks like its resistance, which no longer falls with frequency. Only the inductor still acts, so the gain falls by 20 dB per decade instead of 40 and more of the switching frequency gets through.

</details>

## Where AIPE uses this

The next lesson reads the stability of a loop from the same plot. [The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) writes the inductor of the inverter as the one-pole transfer function $$1/(R + sL)$$ and gives its controller a zero that sits on that pole.

Two lessons build on this one: [Averaging and the small-signal model of the buck converter](../../power-electronics/modelling-and-control/averaging-and-the-buck-small-signal-model.md) and [Voltage-mode control and compensator design](../../power-electronics/modelling-and-control/voltage-mode-control-and-compensator-design.md). No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. V. Oppenheim and A. S. Willsky with S. H. Nawab, *Signals and Systems*, 2nd edition, Prentice Hall, 1997: the chapters on the Laplace transform and on frequency response.
- A. Agarwal and J. H. Lang, *Foundations of Analog and Digital Electronic Circuits*, Morgan Kaufmann, 2005: the chapters on the sinusoidal steady state, impedance and frequency response, and on resonance.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on converter transfer functions.
- MIT 6.003 — Signals and Systems (Fall 2011), https://ocw.mit.edu/courses/6-003-signals-and-systems-fall-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Vectors, matrices and state space](../mathematics/vectors-matrices-and-state-space.md). Next: [Feedback, loop gain and stability margins](feedback-loop-gain-and-stability-margins.md).
