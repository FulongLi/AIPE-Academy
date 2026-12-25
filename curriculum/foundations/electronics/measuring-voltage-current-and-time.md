# Measuring voltage, current and time

> Module: `f.electronics` · Basic electronic devices, lesson 2 · Level: beginner · Suggested time: 50 minutes · Lab: `labs/foundations/measurement_basics.py`

An instrument does not show a signal; it shows what it makes of it. This lesson says what a voltmeter, a shunt and an oscilloscope do to a signal, so that you know which number you read.

## What you will be able to do

- Say which number a DC voltmeter, a true-RMS meter and an average-responding meter show of a waveform.
- Compute how much a voltmeter or a shunt changes the circuit it measures.
- Read period and amplitude from an oscilloscope grid, and judge whether a sample rate and a bandwidth are enough.

## The key picture

![A rectangular voltage over two periods, which is what an oscilloscope shows, with two dashed lines across it: the reading of a DC voltmeter at the average and the higher reading of a true-RMS meter](../../../assets/foundations/quantities-and-measurement/q2-readings.svg)

*Figure 1. The voltage that the switch of the small converter makes of 24 V, at the point a later lesson calls the switch node: 24 V for 5 μs of every 10 μs. And what three instruments show of it.*

These are the numbers of [Periodic waveforms: average, RMS and harmonics](../circuits/periodic-waveforms-average-rms-and-harmonics.md): a DC voltmeter shows the average, 12 V, and a true-RMS meter that includes the DC part 16.97 V. Only the oscilloscope shows the shape.

## A meter changes what it measures

![Two circuits of the same form: a source, a resistor in the upper wire, a second resistor across the output and a box for the voltmeter connected across the second resistor; in the first circuit the resistors are large and the meter reads low, in the second they are small and it reads almost exactly](../../../assets/foundations/quantities-and-measurement/q2-loading.svg)

*Figure 2. Two dividers on 24 V, measured with a voltmeter of 10 MΩ. The meter and the shunt of this section are assumed and describe no product.*

A voltmeter is a large resistance in parallel with what it measures. Across the lower of two resistors of 1 MΩ, a meter of 10 MΩ shows 11.43 V instead of 12 V: 4.8 % low. On two resistors of 1 kΩ it is 0.005 % low: what counts is the meter's resistance against that of the circuit.

A current is read from the voltage across a small resistance in series, a shunt. A shunt of 10 mΩ carrying 2.5 A drops 25 mV and turns 62.5 mW into heat.

More digits do not make a reading more accurate: 11.43 V has four and is 4.8 % low. Resolution is the smallest step shown; accuracy is closeness to the truth.

## Not every AC meter shows the RMS value

![Three small waveforms, a sine, a square wave and a triangle, each with its true RMS value and the reading of an average-responding meter: equal for the sine, too high for the square wave, too low for the triangle](../../../assets/foundations/quantities-and-measurement/q2-meters.svg)

*Figure 3. A sine of 230 V RMS, the alternating part of the rectangle of Figure 1, and the ripple of the converter's inductor current, 0.4 A from peak to peak.*

On its AC range a meter first removes the average. A true-RMS meter finds the RMS value of the rest. An average-responding meter rectifies the rest, averages it and multiplies by 1.111, the ratio of RMS value to that average for a sine.

For a sine this is exact. What is left of the rectangle is a square wave of ±12 V with an RMS value of 12.00 V (equal to the DC reading of 12 V only at a duty cycle of 0.5), and this meter shows 13.33 V, 11.1 % too much. For the triangular ripple of 115.5 mA RMS it shows 111.1 mA, 3.8 % too little.

So ask of every AC reading: true-RMS or not, with the DC part or without?

## An oscilloscope draws voltage against time

![A grid of ten by eight divisions with a rectangular waveform; an arrow across marks five divisions from one rising edge to the next, an arrow upwards marks 4.8 divisions from the bottom to the top of the waveform, and a dot on the first rising edge marks the trigger](../../../assets/foundations/quantities-and-measurement/q2-scope.svg)

*Figure 4. The rectangle of Figure 1 on the grid of an oscilloscope, at 5 V and 2 μs per division.*

An oscilloscope draws voltage upwards and time across, on a grid of divisions with two settings: volts per division and time per division. Here one period is 5 divisions across, so 10 μs, and the waveform is 4.8 divisions tall, so 24 V.

The trigger holds the picture still: the instrument waits until the voltage crosses a chosen level in a chosen direction, here 12 V rising, and starts every sweep there. With a trigger that does not fit the signal, the picture runs.

## Too few samples show a wrong signal

![A fast sine drawn thin and, through a few dots that lie on it, a line that forms a much slower wave](../../../assets/foundations/quantities-and-measurement/q2-sampling.svg)

*Figure 5. A sine of 100 kHz sampled at 125 kHz, 1.25 samples per period; on the AIPE website the sample rate can be changed.*

A digital instrument takes samples at fixed intervals and draws a line through them. With 20 samples per period the line is the sine. With 5 it is angular but repeats at the right frequency.

With 1.25 samples per period the line is a slow wave of 25 kHz that is not in the signal. This is aliasing: the instrument shows the distance from the signal frequency to the nearest multiple of the sample rate, here 125 kHz less 100 kHz. The rule: more than 2 samples per period for the frequency, so more than 200 kHz here, and 10 or 20 for the shape.

Exactly 2 are not enough: they can all fall on zero crossings and show nothing.

## Bandwidth sets the fastest edge

![Three curves that rise from zero to one: a straight ramp, a curve that follows it closely and a slower, rounded curve that reaches the top much later](../../../assets/foundations/quantities-and-measurement/q2-bandwidth.svg)

*Figure 6. An edge with a rise time of 10 ns from 10 % to 90 % (assumed; the straight ramp lasts 12.5 ns) and what first-order instruments of 200 MHz and 20 MHz (assumed, describe no product) show of it.*

Every instrument is a low-pass filter. The simplest answers a step as the RC circuit of [Capacitors, inductors and RC/RL transients](../circuits/capacitors-inductors-and-rc-rl-transients.md) does, with a time constant $$\tau$$. Its bandwidth $$B = 1/(2\pi\tau)$$ is the frequency at which it shows a sine at 0.707 of its amplitude; a later lesson, [Transfer functions and Bode plots](../signals/transfer-functions-and-bode-plots.md), shows why.

It needs $$\tau \ln 9$$ to rise from 10 % to 90 % of a step, its own rise time:

$$
t_\mathrm{r} = \frac{\ln 9}{2\pi B} \approx \frac{0.35}{B}
$$

For 20 MHz it is 17.48 ns. An edge with the rise time $$t_\mathrm{edge}$$ is shown slower, roughly by the root sum of squares:

$$
t_\mathrm{shown} \approx \sqrt{t_\mathrm{edge}^2 + t_\mathrm{r}^2}
$$

An edge with a rise time of 10 ns appears as 20.1 ns with 20 MHz and as 10.2 ns with 200 MHz. The rule is an approximation: for the straight ramp of Figure 6 the lab finds 20.5 ns and 10.1 ns. Either way the slower instrument shows mostly itself.

## Worked example

The rectangle of Figure 1 (24 V, duty cycle 0.5) and the converter's load current.

1. DC voltmeter: the average, 0.5 × 24 V = 12 V.
2. True-RMS meter with the DC part: $$\sqrt{0.5}$$ × 24 V = 16.97 V.
3. Voltmeter of 10 MΩ across the lower of two resistors of 1 MΩ: 11.43 V instead of 12 V, 4.8 % low; with 1 kΩ, 0.005 % low.
4. Load current of 2.5 A through a shunt of 10 mΩ: 25 mV and 62.5 mW.
5. Oscilloscope of 20 MHz: own rise time 17.48 ns, so an edge of 10 ns appears as about 20.1 ns.

A calculation on ideal shapes and assumed instruments, not a measurement.

## Try it

```sh
python labs/foundations/measurement_basics.py
python labs/foundations/measurement_basics.py --meter-resistance 1e6
python labs/foundations/measurement_basics.py --duty 0.25
```

The script needs only Python. This lesson's numbers stand in `readings`, `loading`, `shunt`, `average_responding` and `bandwidth`.

Predict first: at a duty cycle of 0.25, does the average-responding meter show too much or too little?

## Check yourself

1. A voltmeter of 1 MΩ measures the lower of two resistors of 100 kΩ on a source of 10 V. What does it show, and by how much is it wrong?
2. A shunt of 1 mΩ carries 50 A. Which voltage does it give, and how much heat?
3. An average-responding meter shows 100 V for a square wave without a DC part. What is the true RMS value?
4. An oscilloscope is set to 2 V and 500 μs per division. A sine is 6 divisions tall and its peaks are 4 divisions apart. What are its peak value, its period and its frequency?
5. A sine of 1 MHz is sampled at 1.2 MHz. Which frequency does the instrument show? And which bandwidth gives a first-order instrument a rise time of 3.5 ns?

<details><summary>Answers</summary>

1. The meter and the lower resistor in parallel are 90.9 kΩ, so it shows 10 V × 90.9/190.9 = 4.76 V instead of 5 V: 4.8 % low.
2. 50 A × 1 mΩ = 50 mV, and 50 mV × 50 A = 2.5 W.
3. A square wave has the same RMS value and rectified average, so the meter shows 1.111 times too much: 100 V / 1.111 = 90.0 V.
4. From bottom to top 6 × 2 V = 12 V, so the peak is 6 V. The period is 4 × 500 μs = 2 ms and the frequency 500 Hz.
5. The nearest multiple of the sample rate is 1.2 MHz itself, so it shows 1.2 MHz less 1 MHz, 200 kHz: fewer than 2 samples per period. $$B$$ = 0.35 / 3.5 ns = 100 MHz.

</details>

## Where AIPE uses this

[Conduction and switching behaviour of MOSFETs and IGBTs](../../power-electronics/devices-and-components/conduction-and-switching-behaviour.md) follows edges that last some tens of nanoseconds. Its waveforms come from a circuit model; for how the switching energies are measured it points to the double-pulse test.

Probing them, with ground leads, differential probes and common-mode voltage, is left to [Probing switching waveforms](../../power-electronics/practical-design/probing-switching-waveforms.md) in the power-electronics course. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- P. Horowitz and W. Hill, *The Art of Electronics*, 3rd edition, Cambridge University Press, 2015: the parts on multimeters and on the oscilloscope.
- A. Agarwal and J. H. Lang, *Foundations of Analog and Digital Electronic Circuits*, Morgan Kaufmann, 2005: the chapters on resistive networks and on first-order transients.
- MIT 6.002 — Circuits and Electronics (Spring 2007), https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Diodes and transistors as switches](diodes-and-transistors-as-switches.md). Next: [Magnetic circuits, inductance and saturation](../electromagnetism/magnetic-circuits-and-inductance.md).
