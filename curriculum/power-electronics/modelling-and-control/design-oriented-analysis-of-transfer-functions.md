# Design-oriented analysis of transfer functions

> Module: `pe.modelling` · Converter modelling, lesson 2 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/control_corners.py`

The previous lesson ended with a formula for how the output voltage answers the duty cycle. A formula can be evaluated; a designer wants to see where the curve bends and which component moves each bend. This lesson rewrites the formula to be read that way.

## What you will be able to do

- Write a converter transfer function in factored form: a gain, zeros and poles.
- Sketch its Bode magnitude with straight lines and say how far the lines are from the exact curve.
- Say which components set each corner frequency and each damping.

## The key picture

![A magnitude plot on a logarithmic frequency axis: the exact curve is flat, peaks at the resonance and then falls; three straight lines follow it and meet at two marked corner frequencies](../../../assets/power-electronics/modelling-and-control/m2-bode.svg)

*Figure 1. Control-to-output magnitude of the 24 V to 12 V converter with its three straight lines. On the AIPE website the capacitance can be changed.*

The curve has three features: a flat level, a corner with a peak at the resonance $$f_0$$, and a second corner at $$f_z$$ (both in Hz) where the fall becomes less steep. Each is one factor of the formula and belongs to a few components.

## Three factors

![Four curves against frequency: a horizontal line for the gain, a curve that bends upwards for the zero, a curve with a peak and a steep fall for the pole pair, and their sum](../../../assets/power-electronics/modelling-and-control/m2-factors.svg)

*Figure 2. The three factors of the transfer function and their product, in decibels.*

The previous lesson's control-to-output transfer function $$G_{vd}$$, in volts per unit of duty cycle, is a product:

$$
G_{vd}(s) = G_0\,\frac{1 + \dfrac{s}{\omega_z}}{1 + \dfrac{s}{Q\,\omega_0} + \dfrac{s^2}{\omega_0^2}}
$$

Here $$s$$ is the complex frequency in rad/s, $$G_0$$ the gain in V, $$\omega_z = 2\pi f_z$$ the corner of the zero and $$\omega_0 = 2\pi f_0$$ the resonance of the pole pair, both in rad/s, and $$Q$$ the quality factor, a pure number. In decibels a product is a sum: the plot is three simple shapes added.

With the input voltage $$V_{in}$$ in V, the inductance $$L$$ in H, the capacitance $$C$$ in F, the load resistance $$R$$ and the series resistance $$r$$ of the capacitor in Ω, comparing with the circuit gives

$$
G_0 = V_{in}, \qquad \omega_0 = \frac{1}{\sqrt{L\,C\,(1 + r/R)}}, \qquad \omega_z = \frac{1}{r\,C}, \qquad \frac{1}{Q} = \frac{\omega_0 L}{R} + \omega_0\,r\,C
$$

## A corner is where two impedances are equal

![Five rows on a frequency axis, each with a dot for the resonance and a dot for the zero: the design, and the inductance, the capacitance, the load resistance and the series resistance doubled in turn, with arrows where a dot has moved](../../../assets/power-electronics/modelling-and-control/m2-who.svg)

*Figure 3. Resonance, zero and Q of the design and with one component doubled at a time.*

The lines can also be read from the circuit. At low frequency the inductor is nearly a short circuit and the capacitor nearly open, so the output is the average of the switch node: the flat line at $$V_{in}$$.

Above the resonance the inductor's impedance $$\omega L$$, with $$\omega$$ the angular frequency in rad/s, is large and the capacitor's $$1/(\omega C)$$ is small, smaller than the load. The two form a divider of $$1/(\omega^2 L C)$$, a line that falls by 40 dB per decade. It meets the flat line where $$\omega L = 1/(\omega C)$$, so inductor and capacitor set $$f_0$$.

Higher still, the capacitor's impedance falls below its series resistance, and the divider becomes $$r/(\omega L)$$: 20 dB per decade, with the capacitance gone from it. The corner lies where $$1/(\omega C) = r$$, so the capacitor and its series resistance set $$f_z$$. Figure 3 confirms it: each component moves only its own corners.

## Damping has two sources

![Quality factor against load resistance on logarithmic axes: a rising straight line for the load alone, a horizontal line for the series resistance alone, and the real curve below both, with a dot at the design](../../../assets/power-electronics/modelling-and-control/m2-damping.svg)

*Figure 4. Q of the pole pair against the load resistance; the dot is the design.*

At the resonance, energy swings between inductor and capacitor, and every resistor takes a little of it each cycle. Both elements then have the same impedance, the characteristic resistance $$R_0$$ in Ω. The load damps in proportion to $$R_0/R$$ and the series resistance in proportion to $$r/R_0$$, and the two add:

$$
\frac{1}{Q} \approx \frac{R_0}{R} + \frac{r}{R_0}, \qquad R_0 = \sqrt{\frac{L}{C}}
$$

A light load therefore damps little. Even with no load $$Q$$ stays finite: the series resistance alone holds it at $$R_0/r$$, here 24.5. Below $$Q$$ = 0.5 the pole pair splits into two real poles, and the corner into two.

## How wrong the lines are

![One curve against frequency, the exact magnitude minus the straight lines: near zero at low frequency, a sharp peak at the resonance, a low hump at the zero](../../../assets/power-electronics/modelling-and-control/m2-error.svg)

*Figure 5. Exact curve minus straight lines for the design.*

At $$s = j\omega_0$$, with $$j$$ the imaginary unit, the first and the last term of the denominator cancel and $$j/Q$$ is left. So at the resonance the curve stands above the corner of the lines by the factor $$Q$$:

$$
20\log_{10} Q
$$

in decibels, here 10.6 dB. At the zero the factor is $$\lvert 1 + j \rvert = \sqrt{2}$$, which is 3.0 dB.

Away from a corner the error dies quickly: a decade below the resonance, 0.08 dB. An octave below it is still 2.3 dB, so a sketch is the lines plus one correction at each corner.

## The same reading for the output impedance

![Four curves on logarithmic axes: the inductor's impedance rising, the impedance of the capacitor with its series resistance falling and then levelling off, a horizontal line for the load, and the output impedance, which follows the inductor, peaks where inductor and capacitor cross and then follows the capacitor branch](../../../assets/power-electronics/modelling-and-control/m2-impedance.svg)

*Figure 6. Open-loop output impedance of the design and the impedance of each of its three branches.*

The output impedance $$Z_{out}$$, in Ω, is what a change of load current meets while the duty cycle is held. Seen from the output, three branches lie in parallel: the inductor, the capacitor with its series resistance, and the load. Away from the resonance the smallest wins: first the inductor, then the capacitor branch, which ends on its series resistance.

$$
Z_{out}(s) = s\,L\,\frac{1 + \dfrac{s}{\omega_z}}{1 + \dfrac{s}{Q\,\omega_0} + \dfrac{s^2}{\omega_0^2}}
$$

The denominator is that of $$G_{vd}$$. Every transfer function of this circuit has the same poles; only the gain and the zeros differ, so the corners need to be found once.

## Worked example

The running converter: 24 V in, 150 μH, 100 μF, a load of 4.8 Ω and a capacitor series resistance of 0.05 Ω (assumed, describes no product).

1. Gain: $$G_0$$ = 24 V per unit of duty cycle, which is 27.6 dB.
2. Resonance: $$f_0$$ = 1.29 kHz, set by the inductor and the capacitor.
3. Damping: the load alone would give $$Q = R/R_0$$ = 3.92; with the series resistance $$Q$$ = 3.40. At the resonance the curve stands 10.6 dB above the corner.
4. Zero: $$f_z = 1/(2\pi r C)$$ = 31.8 kHz.
5. Sketch: flat at 27.6 dB up to 1.29 kHz, then down the steep line. At 10 kHz the line reads −7.9 dB and the exact curve −7.4 dB.
6. Output impedance: its peak at the resonance is 4.14 Ω, below the load resistance.

A model result on ideal elements, not a measurement. The averaged model behind it holds only well below the switching frequency.

## Try it

```sh
python labs/power-electronics/control_corners.py
python labs/power-electronics/control_corners.py --capacitance 220e-6
python labs/power-electronics/control_corners.py --esr 0.1 --no-simulation
```

The script needs only Python and no AIPE tool. It checks its factored forms against the divider of the circuit at nine frequencies, and compares two points of the curve with the switched simulation of `labs/power-electronics/control_core.py`, which contains no averaging; with `--no-simulation` it says that this part was skipped. Predict first: when the capacitance is doubled, which of the three straight lines moves?

## Check yourself

1. A buck converter has 48 V in, 22 μH, 47 μF, a load of 2 Ω and a capacitor series resistance of 20 mΩ. Find $$G_0$$ in decibels, $$f_0$$ and $$f_z$$.
2. Find $$R_0$$ and $$Q$$ of that converter. How far above the corner of the lines does the curve stand at the resonance?
3. What do the straight lines of that converter read at 50 kHz?
4. The load of that converter is removed. What is $$Q$$ now, and what sets it?
5. The capacitor is exchanged for one of the same capacitance with a quarter of the series resistance. Which corners and which lines move?

<details><summary>Answers</summary>

1. $$G_0$$ = 48 V, which is 20 log 48 = 33.6 dB. $$f_0 = 1/(2\pi\sqrt{L C (1 + r/R)})$$ = 4.92 kHz. $$f_z = 1/(2\pi r C)$$ = 169 kHz.
2. $$R_0 = \sqrt{22/47}$$ Ω = 0.684 Ω. $$1/Q \approx 0.684/2 + 0.02/0.684$$ = 0.371, so $$Q$$ ≈ 2.7 and the curve stands 20 log 2.7 = 8.6 dB above the corner.
3. 50 kHz lies between the corners, a factor 50/4.92 = 10.2 above the resonance: the steep line has fallen by 40 log 10.2 = 40.3 dB, to 33.6 dB − 40.3 dB = −6.7 dB.
4. Only the series resistance damps: $$Q = R_0/r$$ = 0.684/0.02 = 34. The peak would stand 31 dB above the corner; a converter is never left like this without a loop or a load.
5. $$f_z$$ moves up four times; $$f_0$$ and $$G_0$$ stay. $$Q$$ rises a little, because the smaller part of the damping shrinks. The last line, $$r/(\omega L)$$, drops by 12 dB; the flat and the steep line stay.

</details>

## Where AIPE uses this

No AIPE tool states corner frequencies or draws straight-line approximations today. The nearest is the procedure [`pe-python-control-analysis`](https://github.com/AIPE-Labs/AIPE-Simulation-Skills/blob/v0.3.1/pe-python-control-analysis/SKILL.md) of AIPE Simulation Skills, which evaluates the control-to-output function of an ideal buck converter numerically. It has no series resistance, hence no zero, and it names no component.

The website article [Small-Signal Modelling from First Principles: A Boost Converter Walkthrough](https://aipel.co.uk/resources/blog/small-signal-modelling-boost-converter/) derives the transfer functions of the boost converter, which can be read by their corners in the same way.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on converter transfer functions.
- J. G. Kassakian, D. J. Perreault, G. C. Verghese and M. F. Schlecht, *Principles of Power Electronics*, 2nd edition, Cambridge University Press, 2023: the chapters on dynamics and control.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous lesson: [Averaging and the small-signal model of the buck converter](averaging-and-the-buck-small-signal-model.md). Next: [Voltage-mode control and compensator design](voltage-mode-control-and-compensator-design.md), which places a compensator's zeros and poles on the corners found here.
