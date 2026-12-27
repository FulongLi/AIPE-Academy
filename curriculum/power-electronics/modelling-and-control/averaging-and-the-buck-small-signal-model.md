# Averaging and the small-signal model of the buck converter

> Module: `pe.modelling` · Converter modelling, lesson 1 · Level: undergraduate · Suggested time: 60 minutes · Lab: `labs/power-electronics/control_averaging.py`

A converter switches, and a switched circuit has no transfer function. Averaged over one switching period it has one, and control loops are designed on it.

## What you will be able to do

- Replace the switches of a buck converter by their average over one period and linearise the result around an operating point.
- Derive the control-to-output transfer function and name its low-frequency gain, its resonance, its Q and its zero.
- Check the model against the switched circuit and say what the average leaves out.

## The key picture

![Two panels over three milliseconds after a step of the duty cycle. Above, the output voltage rises from 12 V, overshoots and rings towards 13.2 V; the switched circuit and the averaged circuit lie on each other. Below, the inductor current of the switched circuit is a band as wide as its ripple, and the averaged current runs through its middle](../../../assets/power-electronics/modelling-and-control/m1-step.svg)

*Figure 1. The duty cycle steps from 0.50 to 0.55: the switched circuit and the averaged circuit.*

The 24 V to 12 V converter of [Buck converter fundamentals](../dc-dc-conversion/buck-converter-fundamentals.md) with 150 μH and 100 μF, at a fixed duty cycle. The slow ringing belongs to inductor and capacitor, the fast ripple to the switching; the average keeps the ringing.

## Averaging over one period

![The averaged circuit of the buck converter, with a controlled voltage source in place of the switches, then the inductor, the capacitor with its series resistance, and the load](../../../assets/power-electronics/modelling-and-control/m1-averaged-circuit.svg)

*Figure 2. The averaged circuit: one controlled source where the switches were.*

For the share $$d$$, the duty cycle, of the switching period $$T$$ (s) the switch node is at the input voltage $$v_{in}$$ (V), and at zero for the rest. Anything much slower sees only the average:

$$
\bar{v}_{sw} = d\,v_{in}
$$

A source of that value in place of source and switches leaves no switch. With $$L$$ (H) and $$C$$ (F), the load $$R$$ (Ω), the inductor current $$i_L$$ (A), the voltage $$v_C$$ (V) inside the capacitor and the output voltage $$v_{out}$$ (V), the averages obey

$$
L\,\frac{d\bar{i}_L}{dt} = d\,v_{in} - \bar{v}_{out}
$$

$$
C\,\frac{d\bar{v}_C}{dt} = \bar{i}_L - \frac{\bar{v}_{out}}{R}
$$

The output is $$v_C$$ plus the drop of the capacitor current across its series resistance $$r_C$$ (Ω). With both derivatives at zero this is volt-second and charge balance: $$V_{out} = D\,V_{in}$$.

## Small signals around an operating point

![Two curves against a relative perturbation from 0 to 50 percent: a straight line for the two linear terms and a curve above it for the exact change of the product; the gap between them is shaded and is 0.12 V at 10 percent](../../../assets/power-electronics/modelling-and-control/m1-linearise.svg)

*Figure 3. The product of duty cycle and input voltage when both rise by the same share.*

Write each quantity as its steady value, in capitals, plus a small change with a hat: $$d = D + \hat{d}$$, $$v_{in} = V_{in} + \hat{v}_{in}$$. The averaged equations are linear except for one product:

$$
d\,v_{in} = D\,V_{in} + V_{in}\,\hat{d}
$$

$$
{} + D\,\hat{v}_{in} + \hat{d}\,\hat{v}_{in}
$$

The first term is the operating point; the next two are linear and kept; the last, a product of two small changes, is dropped. With 10 % on both, the kept terms sum to 2.4 V and the dropped one is 0.12 V.

With a constant input voltage nothing is dropped: the averaged buck converter is linear in the duty cycle while it stays between zero and one.

## The control-to-output transfer function

![A Bode plot from 100 Hz to 50 kHz for a load of 4.8 ohms: the magnitude is flat at 27.6 dB, peaks at the resonance near 1.3 kHz and falls, less steeply beyond the zero near 32 kHz; the phase falls from zero towards minus 180 degrees and comes back towards minus 90 degrees](../../../assets/power-electronics/modelling-and-control/m1-bode.svg)

*Figure 4. Magnitude and phase of the control-to-output transfer function at 4.8 Ω. On the AIPE website the load can be changed.*

With the input voltage held still, the source of Figure 2 is $$V_{in}\,\hat{d}$$ and drives a divider: the inductor above, the capacitor branch in parallel with the load below. With the complex frequency $$s$$ (rad/s), the divider is

$$
G_{vd}(s) = \frac{\hat{v}_{out}}{\hat{d}}
$$

$$
{} = V_{in}\,\frac{1 + s/\omega_z}{1 + \dfrac{s}{Q\,\omega_0} + \dfrac{s^2}{\omega_0^2}}
$$

$$
\omega_0 = \frac{1}{\sqrt{L\,C\,(1 + r_C/R)}}
$$

$$
Q = \frac{1}{\omega_0\,(L/R + r_C\,C)}
$$

$$
\omega_z = \frac{1}{r_C\,C}
$$

Slow changes pass with the gain $$V_{in}$$, in volts per unit of duty cycle. In decibels (twenty times the logarithm of the magnitude), 0 dB is 1 V per unit of duty cycle.

At the resonance $$\omega_0$$ (rad/s) inductor and capacitor exchange energy, and only the load and $$r_C$$ damp them: the quality factor $$Q$$ says how high the peak stands, and a lighter load raises it. Above $$\omega_z$$ (rad/s) the capacitor branch is its resistance, and the slope and the phase recover.

## Asking the switched circuit

![The Bode plot of the model from 500 Hz to 50 kHz with six points on it, at 1, 1.25, 2, 5, 10 and 25 kHz, read from the switched simulation; in magnitude and in phase the points lie on the line](../../../assets/power-electronics/modelling-and-control/m1-measured.svg)

*Figure 5. The model as a line, the switched circuit as points.*

The lab steps the switched circuit in time, adds a sine of amplitude 0.02 to its duty cycle and reads the part of the output voltage at that frequency, with no average and no transfer function.

Six such points up to 25 kHz lie on the model's curve. What remains at 25 kHz shrinks with the test sine: it belongs to the test signal, not to the average.

## What the average leaves out

![Two curves from 1 kHz to 50 kHz: the answer at the test frequency falls steeply, the echo at the switching frequency less the test frequency rises slowly from minus 37 dB to minus 30 dB; the gap is 41.9 dB at 5 kHz and 13.1 dB at 25 kHz, and the curves meet at 50 kHz](../../../assets/power-electronics/modelling-and-control/m1-echo.svg)

*Figure 6. The output at the test frequency and its echo at the switching frequency less the test frequency; switching at 100 kHz.*

First the ripple: 0.4 A in the inductor and, with the capacitor's assumed series resistance of 0.05 Ω, 20 mV at the output are not in the model. Second, the duty cycle acts once per period, when the switch node falls: a change adds or removes one sliver of voltage per period, so the switch node carries a sampled copy of $$\hat{d}$$.

A signal of frequency $$f$$ sampled at the switching frequency $$f_s$$ (both in Hz) also holds $$f_s - f$$: an echo, as large at the switch node as the signal itself. At 5 kHz the filter leaves the echo 41.9 dB below the answer. At 25 kHz the distance is 13.1 dB, and at 50 kHz the two are one frequency.

A feedback loop returns the echo to the duty cycle, so the model is trusted only well below $$f_s/2$$. It also assumes continuous inductor current and no saturation.

## Worked example

The converter of this course: 24 V in, a duty cycle of 0.5, 150 μH, 100 μF with a series resistance of 0.05 Ω (assumed, describes no product) and a load of 4.8 Ω.

1. Low-frequency gain: 24 V per unit of duty cycle, which is 27.6 dB.
2. Pole pair: resonance at 1.29 kHz, a Q of 3.40, a peak 10.7 dB above the low-frequency gain.
3. Zero of the capacitor branch: 31.8 kHz.
4. Raise the duty cycle by 0.05: the output settles at 13.2 V after a peak of 13.95 V in both circuits.
5. Six points read from the switched simulation differ from the model by 0.006 dB and 0.001° at most.

Results of an averaged model and a simulation of ideal elements, not a measurement.

## Try it

```sh
python labs/power-electronics/control_averaging.py
python labs/power-electronics/control_averaging.py --load 48
python labs/power-electronics/control_averaging.py --duty-step 0.2 --no-simulation
```

The script needs only Python and uses no AIPE tool. It derives the transfer function of Figure 4 twice and checks it against its own switched simulation; with `--no-simulation` it says what it skipped. Predict first: at a load of 48 Ω, does the peak rise or fall, and does the low-frequency gain move?

## Check yourself

1. A buck converter runs from 48 V. What is the low-frequency gain of its control-to-output transfer function, in volts and in dB?
2. A buck converter has 100 μH, 100 μF without series resistance and a load of 10 Ω. Where is the resonance, and what is Q?
3. At a duty cycle of 0.4 and 20 V in, both rise by 5 %. What are the two linear terms and the dropped term of the switch-node average?
4. Why does the load change the peak and not the low-frequency gain?
5. A converter switches at 200 kHz and its duty cycle is wobbled at 80 kHz. Where is the echo, and what does the averaged model say about it?

<details><summary>Answers</summary>

1. 48 V per unit of duty cycle; 20 log(48) = 33.6 dB.
2. $$\omega_0 = 1/\sqrt{LC}$$ = 10 000 rad/s, which is 1.59 kHz. Without series resistance $$Q = R/\sqrt{L/C}$$ = 10 Ω/1 Ω = 10.
3. The changes are 0.02 and 1 V. Linear terms: 20 V × 0.02 = 0.4 V and 0.4 × 1 V = 0.4 V. Dropped: 0.02 × 1 V = 0.02 V.
4. At low frequency the inductor is a short circuit and the capacitor an open one, so the output is the source $$V_{in}\,\hat{d}$$ whatever the load. At the resonance the load is the main path that takes energy out of inductor and capacitor: the less it takes, the higher the peak.
5. At 200 kHz − 80 kHz = 120 kHz. The averaged model says nothing about it: it gives the output at 80 kHz only. So close to half the switching frequency the echo is not small beside the answer.

</details>

## Where AIPE uses this

No AIPE tool derives or checks the small-signal model of a buck converter. The nearest is [pe-python-control-analysis](https://github.com/AIPE-Labs/AIPE-Simulation-Skills/blob/v0.3.1/pe-python-control-analysis/SKILL.md), a prototype skill of AIPE Simulation Skills whose script evaluates the ideal transfer function for its own example values, without series resistance or a switched check. [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/models.md) sizes a buck converter's inductor and capacitor and holds no transfer function for it.

For the boost converter and its right-half-plane zero, read the AIPE article [Small-Signal Modelling from First Principles: A Boost Converter Walkthrough](https://aipel.co.uk/resources/blog/small-signal-modelling-boost-converter/).

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapters on AC equivalent circuit modelling and on converter transfer functions.
- J. G. Kassakian, D. J. Perreault, G. C. Verghese and M. F. Schlecht, *Principles of Power Electronics*, 2nd edition, Cambridge University Press, 2023: the part on dynamics and control.

Previous: [Cooling surface-mount devices through the board](../losses-and-thermal/pcb-cooling-of-surface-mount-devices.md); this lesson builds on [Buck converter fundamentals](../dc-dc-conversion/buck-converter-fundamentals.md) and [Transfer functions and Bode plots](../../foundations/signals/transfer-functions-and-bode-plots.md). Next: [Design-oriented analysis of transfer functions](design-oriented-analysis-of-transfer-functions.md).
