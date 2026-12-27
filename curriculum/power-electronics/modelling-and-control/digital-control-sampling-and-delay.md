# Digital control: sampling, delay and discrete compensators

> Module: `pe.control` · Feedback and digital control, lesson 5 · Level: undergraduate · Suggested time: 60 minutes · Lab: `labs/power-electronics/control_digital.py`

The 66.2° of phase margin that [Voltage-mode control and compensator design](voltage-mode-control-and-compensator-design.md) reached belong to an analogue loop without delay. A processor can do that compensator's work with a few multiplications per period, but it acts late. This lesson asks how late, what that costs the loop, and how to design with it.

## What you will be able to do

- Count the delay from a sample to the switching edge it moves, and the phase it costs at the crossover frequency.
- Choose the sampling instant, knowing what a sample of a rippling voltage reads.
- Turn a compensator into a difference equation and design it with the delay counted.

## The key picture

![Three plots on one time axis over four switching periods. The output voltage starts to fall when the load steps at time zero, with a dot for the sample at the start of each period. Below it the sawtooth of the modulator and the control value it holds, which changes only at the start of the period after the sample. At the bottom the state of the upper switch. A highlighted band runs from the sample at time zero to the falling edge one and a half periods later.](../../../assets/power-electronics/modelling-and-control/k5-timing.svg)

*Figure 1. One period of computing and the modulator's own wait: the first edge that the sample at time zero can move comes 15 μs later. The loop is the one designed at the end of this lesson; the sample at time zero already reads the drop that the load step causes across the series resistance of the capacitor, and the answering edge moves from 15.0 μs to 15.5 μs.*

The converter is the one of this course, 24 V in, 12 V out, 100 kHz, with the voltage loop of that lesson. A processor now closes it: it samples the output voltage at the start of each switching period $$T$$ (s) and computes a new control value during the period (an assumed timing, describing no product).

The modulator takes that value at the start of the next period, and its falling edge comes the share $$D$$ of a period later, $$D$$ being the duty cycle. From sample to edge the delay $$T_d$$ (s) is

$$
T_d = T + D\,T
$$

which is 10 μs plus 5 μs: 15 μs, or 1.5 periods at the duty cycle of 0.5.

A modulator with a symmetric carrier, as in [The dq frame and the current loop](../ac-dc-and-dc-ac/dq-frame-and-current-loop.md), waits half a period on average at any duty cycle; the two agree only here.

## Delay costs phase

![One plot of phase against frequency from 2 kHz to 50 kHz. A dashed curve is the phase of the loop without delay; a solid curve, the phase with one and a half periods of delay, falls away from it faster and faster. At the crossover frequency of 10 kHz a highlighted bar shows the small phase margin left above minus 180 degrees.](../../../assets/power-electronics/modelling-and-control/k5-delay.svg)

*Figure 2. The phase of the analogue loop with a delay added; on the AIPE website the delay can be changed from none to 2.5 periods.*

A pure delay passes a sine wave of any frequency at full size and shifts it by the same time. The phase it costs therefore grows in proportion to the frequency $$f$$ (Hz):

$$
\varphi_d = 360^\circ \cdot f \cdot T_d
$$

The analogue design crosses at 10 kHz with 66.2° of phase margin. The delay costs 54.0° there and leaves 12.2°. Two periods of delay would leave −5.8°: an unstable loop.

## Where to sample

![Two plots of the output ripple against time. Above, three switching periods of a nearly triangular ripple of about 20 millivolts: dots at the start of each period sit in its valley, dots in the middle of the on-time sit close to its mean, and each row of dots is level. Below, twenty-two periods: dots taken every 1.1 periods trace a slow wave as high as the ripple.](../../../assets/power-electronics/modelling-and-control/k5-sampling.svg)

*Figure 3. The same ripple read by a sampler locked to the switching period and by one that is not (its period of 1.1 switching periods is assumed). Most of the ripple is the inductor's ripple current in the series resistance of the capacitor, 0.05 Ω, an assumed value.*

A sampler cannot tell a frequency above half its own from a lower one: it folds it down (aliasing). Locked to the switching period, it reads the ripple as a constant. At the start of the period that is −9.9 mV from the mean, and because the loop regulates what it samples, the mean output settles 9.9 mV above the reference.

In the middle of the on-time the triangular part of the ripple passes its mean: the sample reads −2.4 mV, and the delay shrinks to 12.5 μs. A sampler that is not locked reads the 19.8 mV of ripple as a 9.1 kHz wave inside the band of a 10 kHz loop, which would chase it.

## From compensator to difference equation

![Two plots against frequency from 100 Hz to 50 kHz: magnitude above, phase below. The curve of the difference equation lies on that of the analogue compensator up to about 10 kHz and parts from it towards 50 kHz, most of all in phase.](../../../assets/power-electronics/modelling-and-control/k5-discrete.svg)

*Figure 4. The compensator of the digital loop as an analogue transfer function and as its difference equation.*

An integrator adds up area: between two samples the processor knows only the errors $$e[n-1]$$ and $$e[n]$$ (V), and the trapezoidal rule (Tustin's method) takes the area as their mean times $$T$$. With $$z^{-1}$$ for "one sample earlier", that replaces every $$s$$ of a transfer function:

$$
s \;\rightarrow\; \frac{2}{T}\,\frac{1 - z^{-1}}{1 + z^{-1}}
$$

Each pole, the integrator included, asks for one more stored sample: a PI becomes one pole and one zero (1P1Z), a type 2 a 2P2Z, a type 3 a 3P3Z. The two-pole two-zero form gives the control value $$y[n]$$ (V) as

$$
y[n] = b_0\,e[n] + b_1\,e[n-1]
$$

$$
{} + b_2\,e[n-2]
$$

$$
{} - a_1\,y[n-1] - a_2\,y[n-2]
$$

Up to 10 kHz the difference equation is off the analogue response by at most 0.3 dB and −0.4°. At 40 kHz it is off by 1.7 dB and −19.9°, because the substitution squeezes every frequency below half the sampling frequency.

## Designing with the delay counted

![One plot of the output voltage deviation against time for two and a half milliseconds after a load step, with three curves. The analogue loop dips about 60 millivolts and is back within half a millisecond. Its compensator discretised as it is dips about twice as far and swings several times. The loop designed with the delay counted dips furthest, does not ring, and returns slowly.](../../../assets/power-electronics/modelling-and-control/k5-load-step.svg)

*Figure 5. The load step from 2.5 A to 3 A for the analogue loop, for its compensator discretised as it is, and for the loop designed with the delay counted.*

Discretised as it is, the type 3 keeps its crossover and loses its margin: the sampled loop, evaluated exactly, has 11.6° and a gain margin of 1.7 dB, and it rings.

The redesign counts the delay. An integrator with two zeros at $$f_z$$ and one pole at $$f_p$$, a 2P2Z, crossing at $$f_c$$ where the converter's phase is $$\varphi_{vd}$$, has

$$
\text{PM} = 90^\circ + \varphi_{vd} + 2\arctan\frac{f_c}{f_z}
$$

$$
{} - \arctan\frac{f_c}{f_p} - 360^\circ \cdot f_c \cdot T_d
$$

With the pole on the zero of the capacitor branch at 31.8 kHz, a crossover of 5 kHz and 60° wanted, the zeros must lie at 335 Hz, far below the 1.29 kHz resonance. The coefficients are $$b_0$$ = 3.7766, $$b_1$$ = −7.3959, $$b_2$$ = 3.6209, $$a_1$$ = −1 and $$a_2$$ = 0, this pole happening to land on $$z = 0$$. This loop is calm, with 10.5 dB of gain margin, and slower: such low zeros leave little low-frequency gain.

## Worked example

1. Delay: 10 μs of computing plus 5 μs in the modulator: 15 μs, 1.5 periods.
2. At the 10 kHz crossover this costs 54.0° of 66.2°: 12.2° remain. The exact sampled loop has 11.6°.
3. Redesign at 5 kHz: the delay costs 27.0°, and 60° of margin puts both zeros at 335 Hz.
4. Check: delay model and exact sampled loop both give 60.0°.
5. Load step: dips of 60.5 mV (analogue), 118.1 mV with ringing (discretised) and 145.1 mV (redesigned, with 2170 μs to stay within 5 mV).

Model results, not a measurement: a delay in the averaged model, the exact sampled loop and a simulation with ideal switches; no rounding in the processor.

## Try it

```sh
python labs/power-electronics/control_digital.py
python labs/power-electronics/control_digital.py --wanted-margin 45
python labs/power-electronics/control_digital.py --sample-at 0.25
```

Standard-library Python. With AIPE Electrical Design installed the script compares its 2P2Z coefficients with that package's `tustin_2p2z`; otherwise it says that it skipped this. Predict first: with 45° wanted instead of 60°, do the zeros move up or down, and what becomes of the 2170 μs?

## Check yourself

1. A converter switches at 50 kHz and its digital loop has 1.5 periods of delay. How much phase does the delay cost at a crossover of 4 kHz?
2. The sample is taken at the start of the period, in the valley of the ripple. The compensator has an integrator. Does the mean output sit on the reference?
3. A sampler runs at 100 kHz. What does it read of a 70 kHz sine wave, and what of the 100 kHz ripple when it is locked to it?
4. Write the difference equation of an integrator $$\omega_i/s$$ by the trapezoidal rule, and its coefficients for $$\omega_i T$$ = 0.02.
5. The loop discretised as it is has a gain margin of 1.7 dB, the redesigned one 10.5 dB. By what factor may the loop gain rise in each before the loop is unstable, and what raises it?

<details><summary>Answers</summary>

1. $$T_d$$ = 1.5 × 20 μs = 30 μs, and 360° × 4000 Hz × 30 μs = 43.2°.
2. No. The integrator drives the error it is given to zero, and that is the error of the sample. The mean lies above the reference by what the sample reads below the mean, 9.9 mV here. A design can subtract it from the reference, but only at one operating point: the ripple changes with input voltage and duty cycle.
3. A sine wave at 100 − 70 = 30 kHz, which it cannot tell from a real one. The ripple it reads as a frequency of zero: a constant.
4. $$y[n] = y[n-1]$$ $${} + \tfrac{\omega_i T}{2}\,(e[n] + e[n-1])$$, so $$b_0 = b_1$$ = 0.01 and $$a_1$$ = −1: a 1P1Z.
5. A margin of $$x$$ dB is the factor $$10^{x/20}$$: about 1.2 and about 3.3. The loop gain is proportional to the input voltage, so a higher input voltage raises it; so does a smaller ramp of the modulator.

</details>

## Where AIPE uses this

No AIPE tool designs the voltage loop of a buck converter. [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/dab-control.md) holds discrete parts for a plant its user supplies: a PI, a 2P2Z of the form used here (neither a type 2 nor a type 3), its trapezoidal coefficients (`tustin_2p2z`, which the lab reproduces) and margins of a sampled loop with delays. It works them out for a dual active bridge and the inverter's current loop only, on averaged plants.

The website article [Buck Converter: From Zero to Everything](https://aipel.co.uk/resources/blog/buck-converter-from-zero-to-everything/#implementation) adds feedforward and anti-windup to a discrete PI.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- L. Corradini, D. Maksimović, P. Mattavelli and R. Zane, *Digital Control of High-Frequency Switched-Mode Power Converters*, Wiley-IEEE Press, 2015: the chapters on the digital loop and on compensator design.
- S. Buso and P. Mattavelli, *Digital Control in Power Electronics*, 2nd edition, Morgan & Claypool, 2015: sampling, delay and the digital modulator.
- MIT 6.003 — Signals and Systems (Fall 2011), https://ocw.mit.edu/courses/6-003-signals-and-systems-fall-2011/
- MIT 6.302 — Feedback Systems (Spring 2007), https://ocw.mit.edu/courses/6-302-feedback-systems-spring-2007/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Cascaded loops, limits and anti-windup](cascaded-loops-limits-and-anti-windup.md). Next: [The dq frame and the current loop](../ac-dc-and-dc-ac/dq-frame-and-current-loop.md), where computing and the hold of a symmetric-carrier modulator make 1.5 periods of delay at any duty cycle. This lesson builds on [Voltage-mode control and compensator design](voltage-mode-control-and-compensator-design.md) and [Current-mode control](current-mode-control.md).
