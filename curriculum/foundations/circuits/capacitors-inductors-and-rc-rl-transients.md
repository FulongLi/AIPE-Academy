# Capacitors, inductors and RC/RL transients

> Module: `f.dynamics` · Energy storage dynamics, lesson 1 · Level: beginner · Suggested time: 45 minutes · Lab: `labs/foundations/storage_transients.py`

A resistor has no memory: its current follows its voltage at once. A capacitor and an inductor store energy, and that gives a circuit a past.

## What you will be able to do

- Find the slope of a capacitor voltage from its current, and of an inductor current from its voltage.
- Predict the step response of an RC and an RL circuit from its time constant.
- State what volt-second balance and charge balance say about a circuit that repeats.

## The key picture

![Two panels: a capacitor with a constant current and a voltage that ramps, and an inductor with a constant voltage and a current that ramps](../../../assets/foundations/storage-and-waveforms/a2-duals.svg)

*Figure 1. The two storage elements. What one does with voltage, the other does with current.*

## A capacitor resists a change of voltage

![A current of 0.5 A that flows for one millisecond, and the capacitor voltage that rises by 5 V in a straight line during that time](../../../assets/foundations/storage-and-waveforms/a2-capacitor.svg)

*Figure 2. A constant current into a capacitor of 100 μF.*

A capacitor holds a charge in proportion to its voltage, $$q = C\,v$$. Current is the rate at which charge arrives, so the current sets the slope of the voltage:

$$
i = C\,\frac{\mathrm{d}v}{\mathrm{d}t}
$$

The current is counted into the terminal whose voltage is counted positive, here and for the inductor below. A jump of the voltage would need an infinite current, so the voltage of a capacitor is continuous. The energy it stores is $$\tfrac12 C v^2$$.

## An inductor resists a change of current

![A voltage of plus 12 V for 5 microseconds and minus 12 V for the next 5, and the inductor current that rises by 0.4 A and falls back](../../../assets/foundations/storage-and-waveforms/a2-inductor.svg)

*Figure 3. A voltage that changes sign across an inductor of 150 μH.*

An inductor is the same statement with voltage and current exchanged. The voltage across it sets the slope of its current:

$$
v = L\,\frac{\mathrm{d}i}{\mathrm{d}t}
$$

A jump of the current would need an infinite voltage, so the current of an inductor is continuous. Its energy is $$\tfrac12 L i^2$$. Interrupt that current with a switch and the inductor raises the voltage until the current finds a path: every converter gives it one.

## The RC step

![The capacitor voltage rising towards 12 V and the current decaying from 2.5 A, over five time constants of 0.48 ms](../../../assets/foundations/storage-and-waveforms/a2-rc-step.svg)

*Figure 4. A source of 12 V switched on to 4.8 Ω in series with 100 μF, which starts uncharged.*

A resistor in series with a source of voltage $$V$$ makes the current depend on the voltage that is still missing, $$i = (V - v)/R$$. Put into the capacitor law, this is the equation of the lesson before:

$$
\frac{\mathrm{d}v}{\mathrm{d}t} = -\frac{v - V}{RC}
$$

The voltage settles exponentially towards $$V$$ with the time constant $$\tau = RC$$. At the first instant the uncharged capacitor looks like a short circuit and the resistor alone sets the current; at the end it carries no current at all.

## The RL step

![The inductor current rising towards 2.5 A and the inductor voltage decaying from 12 V, over five time constants of 31.25 microseconds](../../../assets/foundations/storage-and-waveforms/a2-rl-step.svg)

*Figure 5. The same source switched on to 4.8 Ω in series with 150 μH, which starts without current.*

With an inductor the roles are exchanged. The inductor gets the voltage the resistor does not take, $$v_L = V - R\,i$$, and the current settles towards $$V/R$$ with

$$
\tau = \frac{L}{R}
$$

At the first instant the inductor, still without current, looks like an open circuit and takes the whole voltage. At the end it looks like a wire.

## Balance over a period

![Left: equal positive and negative volt-seconds and a triangular current that repeats. Right: a longer positive part and a current that ends each period 0.16 A higher](../../../assets/foundations/storage-and-waveforms/a2-balance.svg)

*Figure 6. An inductor driven by a voltage that repeats, balanced and unbalanced. On the AIPE website the length of the positive part can be changed.*

Over a time interval the current of an inductor changes by the area under its voltage, divided by $$L$$. If a circuit repeats, the current must return to its starting value, so the area over one period is zero:

$$
\int_0^{T} v_L\,\mathrm{d}t = 0
$$

This is volt-second balance. The same argument for a capacitor says that its current has no average: charge balance. Converters are analysed with these two statements, without solving a single differential equation.

## Worked example

The capacitor and the inductor of a small converter, 100 μF and 150 μH, with a source of 12 V and a resistor of 4.8 Ω.

1. Capacitor with a constant 0.5 A: $$\mathrm{d}v/\mathrm{d}t = i/C$$, which is 5 V every millisecond.
2. Inductor with a constant 12 V: $$\mathrm{d}i/\mathrm{d}t = v/L$$ = 0.08 A/μs, so 0.4 A in 5 μs.
3. RC step from an uncharged capacitor: $$\tau$$ = 4.8 Ω × 100 μF = 0.48 ms. The current starts at 2.5 A, and the voltage is at 7.59 V after one time constant.
4. RL step from zero current: $$\tau$$ = 150 μH/4.8 Ω = 31.25 μs. The current ends at 2.5 A and is at 1.58 A after one time constant.
5. Balance: +12 V for 5 μs and −12 V for 5 μs are +60 μV·s and −60 μV·s. The current returns to where it began.
6. No balance: with 6 μs of positive and 4 μs of negative voltage the current ends every period 0.16 A higher.

A calculation on ideal elements, not a measurement.

## Try it

```sh
python labs/foundations/storage_transients.py
python labs/foundations/storage_transients.py --positive-share 0.6
python labs/foundations/storage_transients.py --resistance 48
```

The script needs only Python. Its output is long because it carries the curves; the numbers of this lesson stand at the head of `capacitor`, `inductor`, `rc_step` and `rl_step`, and in `balance` at the end.

It also solves both steps by stepping the circuit equations and compares the result with the exponentials. Predict first: with ten times the resistance, which time constant becomes longer and which shorter?

## Check yourself

1. A current of 2 A flows into a capacitor of 470 μF. How fast does its voltage rise?
2. An inductor of 10 mH has 5 V across it. By how much does its current change in 2 ms?
3. A capacitor of 10 μF charges through 1 kΩ. What is the time constant, and after what time is the transient practically over?
4. An inductor in a repeating circuit has +20 V for 3 μs of each period. For how long must it have −12 V?
5. A switch opens in series with an inductor that carries current. Why is that dangerous for the switch?

<details><summary>Answers</summary>

1. $$\mathrm{d}v/\mathrm{d}t = i/C$$ = 2 A/470 μF = 4255 V/s, about 4.3 V per millisecond.
2. $$\Delta i = v\,\Delta t/L$$ = 5 V × 2 ms/10 mH = 1 A.
3. $$\tau = RC$$ = 1 kΩ × 10 μF = 10 ms. After five time constants, 50 ms.
4. The areas must cancel: 20 V × 3 μs = 60 μV·s, so 60 μV·s/12 V = 5 μs.
5. The current cannot stop at once. The inductor raises the voltage across the opening switch until the current finds a path, if necessary through the switch itself, as an arc or a breakdown.

</details>

## Where AIPE uses this

The two balances are how every converter of this course is analysed, starting with [the switching cell](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.md), whose inductor and capacitor are those of this lesson. The step responses return as the charging of a DC link and as the first-order blocks of the control lessons. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. Agarwal and J. H. Lang, *Foundations of Analog and Digital Electronic Circuits*, Morgan Kaufmann, 2005: the chapters on energy storage elements and first-order transients.
- J. W. Nilsson and S. A. Riedel, *Electric Circuits*, 11th edition, Pearson, 2019: the chapters on inductance, capacitance and the response of first-order circuits.
- MIT 6.002 — Circuits and Electronics (Spring 2007), https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Rates, areas and first-order equations](../mathematics/rates-areas-and-first-order-equations.md). Next: [Periodic waveforms: average, RMS and harmonics](periodic-waveforms-average-rms-and-harmonics.md).
