# Cascaded loops, limits and anti-windup

> Module: `pe.control` · Feedback and digital control, lesson 4 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/control_cascaded.py`

A voltage loop keeps the output voltage and cares nothing for the current it takes to do so. Put a current loop inside it and the current becomes a signal that can be limited. The price is a second controller, a slower voltage loop and an integrator that must be told when the limit acts.

## What you will be able to do

- Design a PI current loop and a PI voltage loop around it, and say what separating their crossovers buys and costs.
- Limit the inductor current through its reference and predict what an overload then does.
- Explain integrator wind-up and compare clamping with back-calculation.

## The key picture

![Block diagram: the voltage reference enters a summing junction, then a voltage PI controller and a limiter give the current reference; a second junction, a current PI controller and the converter give the inductor current, which feeds load and capacitor; the current returns to the second junction and the output voltage to the first](../../../assets/power-electronics/modelling-and-control/k4-cascade.svg)

*Figure 1. The cascade on the 24 V to 12 V converter: the voltage controller's output, limited, is the reference of the current loop.*

## The inner loop makes the inductor a current source

![Two Bode plots of the closed current loop: the magnitude stays near 0 dB up to about 10 kHz and then falls; the phase is near zero at low frequency and lags more and more above 2 kHz; dots read from the simulation lie on the lines up to 10 kHz](../../../assets/power-electronics/modelling-and-control/k4-inner.svg)

*Figure 2. Closed current loop of the running converter: inductor current per ampere of reference.*

The inner loop is the average current-mode control of the [lesson on current-mode control](current-mode-control.md): a PI controller compares the inductor current $$i_L$$ (A) with a reference $$i_{ref}$$ (A) and sets the duty cycle $$d$$.

Above the resonance of $$L$$ and $$C$$ the plant from duty cycle to inductor current, $$G_{id}$$ in Figure 1, is the inductor alone, $$V_{in}/(sL)$$, with $$V_{in}$$ the input voltage (V) and $$L$$ the inductance (H). The proportional gain $$K_{pi}$$ (1/A) therefore sets the crossover frequency $$f_{ci}$$ (Hz):

$$
K_{pi} \approx \frac{2\pi f_{ci}\,L}{V_{in}}
$$

For 10 kHz this gives 0.393/A; the exact plant and the PI zero, at a fifth of the crossover, make it 0.379/A. The phase margin is 79.0°, the closed-loop bandwidth 11.6 kHz.

The [dq current loop of the inverter](../ac-dc-and-dc-ac/dq-frame-and-current-loop.md) takes its proportional gain from the same rule but puts its zero on the plant pole.

## How far apart to place the two loops

![Output voltage against time after a small step of the reference: it rises from 12 V to the new reference within about half a millisecond and overshoots only slightly; four lines of text above the plot give the crossover, the phase margin, the overshoot and the dip of the load step](../../../assets/power-electronics/modelling-and-control/k4-separation.svg)

*Figure 3. The reference stepped by 0.1 V, with the voltage loop crossing at 2 kHz (averaged model). On the AIPE website the crossover can be raised to 10 kHz.*

The voltage loop commands $$i_{ref}$$ and sees the closed current loop feeding the load $$R$$ (Ω) in parallel with the capacitor branch $$Z_C$$ (Ω):

$$
\frac{\hat v_{out}}{\hat i_{ref}} = \frac{\hat i_L}{\hat i_{ref}}\cdot\frac{R\,Z_C}{R + Z_C}
$$

The second factor is the plant of the current-mode lesson: one pole, at 328 Hz, and no resonance. A second PI is enough, its zero again at a fifth of its crossover. The first factor is one only well below the inner crossover; near it the current lags, and that lag comes straight off the outer phase margin.

At 2 kHz the lag is 4.3° and the margin 87.3°. At 10 kHz they are 50.5° and 47.5°, and the step of Figure 3 overshoots by 24.7 %. At 5 kHz the model still leaves 64.8°.

So the lag alone does not force the customary rule, a fifth of the inner crossover or below. It keeps a reserve for what the model omits: delay, parameter spread and ripple passing through both gains. On the switched circuit the 10 kHz step overshoots by 29.2 %.

The price belongs to the low crossover, not to the cascade. The load step from 2.5 A to 3 A dips by 261.2 mV at 2 kHz and 65 mV at 10 kHz; the single loop, crossing at 10 kHz, dips by 60.5 mV.

## The limit: what a single loop cannot do

![Two plots against time for an overload: with the single voltage loop the inductor current rises to 6 A and the voltage returns to 12 V; with the cascade the current stays at 4 A and the voltage sinks to 8 V](../../../assets/power-electronics/modelling-and-control/k4-limit.svg)

*Figure 4. Overload: the load resistance falls from 4.8 Ω to 2 Ω.*

A voltage loop alone supplies whatever current holds the voltage: 6.0 A here. A limiter on $$i_{ref}$$ limits the mean of the inductor current over a period. With the limit at 4 A (assumed) that mean peaks at 4.3 A and settles at 4.0 A, and the output sinks to 8.0 V.

The ripple rides on top: the instantaneous current reaches 4.5 A. A peak-current comparator, as in the current-mode lesson, stops the peak within the period.

While the limit acts the voltage loop is open: the converter is a current source.

## Wind-up and two cures

![Output voltage and integrator state against time for an overload of 2 ms: with clamping, the thick curve, the integrator stays near its value and the output returns to 12 V with a small overshoot; without anti-windup the integrator climbs far above the limit and the output swings far above 12 V](../../../assets/power-electronics/modelling-and-control/k4-windup.svg)

*Figure 5. The overload of Figure 4, removed after 2 ms. On the AIPE website the treatment of the integrator can be chosen.*

During the overload the voltage error $$e$$ (V) stays large and a plain integrator keeps integrating it. Its state $$x$$ (A) winds up to 25.3 A, far beyond the limit. Afterwards the error must stay negative until it has unwound: the output overshoots by 6.31 V and is within 1 % of 12 V only after 2.91 ms.

Clamping (conditional integration) stops integrating while the output is limited and the error pushes further into the limit: overshoot 0.15 V, back after 0.73 ms. Back-calculation feeds the difference between the limited output $$i_{ref}$$ and the unlimited one $$u$$ (A) into the integrator, with a tracking time $$T_t$$ (s):

$$
\frac{dx}{dt} = K_{iv}\,e + \frac{i_{ref} - u}{T_t}, \qquad u = K_{pv}\,e + x
$$

$$K_{pv}$$ (A/V) and $$K_{iv}$$ (A/(V s)) are the gains of the voltage PI. With $$T_t$$ = 0.1 ms (assumed), below the PI's integral time of 0.40 ms, there is no overshoot and the output is back after 0.88 ms. With 4 ms the integrator is hardly held: 5.41 V of overshoot.

## Worked example

The design of this lesson; current limit and tracking time are assumed and describe no product.

1. Current loop: gain 0.379/A, phase margin 79.0°.
2. Voltage loop: plant pole at 328 Hz, zero of the PI at 400 Hz, gain 1.20 A/V, phase margin 87.3°.
3. Load step: −261.2 mV with the voltage loop at 2 kHz; −60.5 mV for the single type-3 loop at 10 kHz.
4. Overload: 6.0 A with the single loop; 4.0 A and 8.0 V with the cascade.
5. Overload removed: overshoot 6.31 V without anti-windup, 0.15 V with clamping, 0.00 V with back-calculation.

Averaged loop gains and a simulation of the switched circuit with ideal elements, not a measurement.

## Try it

```sh
python labs/power-electronics/control_cascaded.py
python labs/power-electronics/control_cascaded.py --outer-crossover 7e3
python labs/power-electronics/control_cascaded.py --tracking-time 4e-4 --no-measurement
```

The script needs only Python. It checks the current loop against points read from its switched simulation and the load step against the single loop of `control_core.py`, and says what it skipped.

Predict first: with a tracking time of 0.4 ms, about the PI's integral time, is the overshoot nearer to that of clamping or of no anti-windup?

## Check yourself

1. A buck converter has an inductance of 47 μH and an input voltage of 48 V. Which proportional gain puts the crossover of its current loop at 20 kHz, with the inductor alone as the plant?
2. The current loop of question 1 lags its reference by 12° at 6 kHz. Controller and output network alone would leave the voltage loop a phase margin of 80° there. What is the margin?
3. A converter regulates 5 V and its current reference is limited to 10 A. The load becomes 0.2 Ω. What are the inductor current and the output voltage, and what would the current be without the limit?
4. In question 3 the voltage PI has an integral gain of 2000 A/(V s) and no anti-windup. About how far has its integrator moved after 5 ms of overload?
5. Back-calculation with a tracking time of 0.2 ms on that controller: at which steady difference between unlimited and limited output does the integrator stop moving during the overload?

<details><summary>Answers</summary>

1. $$K_{pi}$$ = 2π × 20 kHz × 47 μH / 48 V = 0.123/A.
2. 80° − 12° = 68°.
3. The load would take 5 V / 0.2 Ω = 25 A. The limit holds 10 A, so the output is 10 A × 0.2 Ω = 2 V.
4. The error is 5 V − 2 V = 3 V. The integrator moves by 2000 A/(V s) × 3 V × 5 ms = 30 A, three times the limit.
5. The integrator rests when $$K_{iv} e = (u - i_{ref})/T_t$$: $$u - i_{ref}$$ = 2000 A/(V s) × 3 V × 0.2 ms = 1.2 A.

</details>

## Where AIPE uses this

No AIPE tool designs a cascade for a buck converter. [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/dab-control.md) works out the same structure for a dual active bridge, on an averaged plant: an inner current PI, an outer voltage compensator, a clamp on the current reference, and clamping with tracking anti-windup. The checklist of [AIPE Simulation Skills](https://github.com/AIPE-Labs/AIPE-Simulation-Skills/blob/v0.3.1/pe-control-loop-debug/references/control-loop-checklist.md) names integrator wind-up; it is a written procedure.

The website article [The DC–AC Output Stage of an SST](https://aipel.co.uk/resources/blog/sst-dc-ac-output-stage/) cascades a current and a voltage loop on an inverter.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- K. J. Åström and R. M. Murray, *Feedback Systems: An Introduction for Scientists and Engineers*, 2nd edition, Princeton University Press, 2021: the chapter on PID control, for integrator wind-up.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapters on controller design and on current-programmed control.

Previous lesson: [Input filter design and its interaction with the control loop](input-filter-design-and-loop-interaction.md). Next: [Digital control: sampling, delay and discrete compensators](digital-control-sampling-and-delay.md).
