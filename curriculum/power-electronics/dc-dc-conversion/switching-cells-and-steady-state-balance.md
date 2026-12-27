# The switching cell: buck, boost and the half-bridge

> Module: `pe.topologies` · Converter fundamentals and topologies, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/switching_cell.py`

A resistor can lower a voltage, but it turns the difference into heat. A switch that is fully on or fully off loses almost nothing, and two of them with an inductor are the cell that every converter of this course is built from.

## What you will be able to do

- Find the conversion ratio of the cell, output voltage over input voltage, from volt-second balance, in both directions of power flow.
- Compute the ripple of the inductor current and the average and RMS current of each switch.
- Recognise the buck converter, the boost converter and the inverter leg as one circuit.

## The key picture

![A circuit: a voltage source between two rails, two switches in series between the rails, and from the node between them an inductor that leads to a capacitor and a load](../../../assets/power-electronics/switching-cell/c1-cell.svg)

*Figure 1. The switching cell between a port of higher voltage and a port of lower voltage.*

## Two states

![The cell with the upper switch closed: a thick line runs from the source through the upper switch and the inductor to the load and back](../../../assets/power-electronics/switching-cell/c1-states.svg)

*Figure 2. The two states of the cell; shown here with the upper switch on. On the AIPE website the figure steps between the two.*

The two switches are never on together, because that would short the source, and never off together, apart from a short dead time ignored here, because the inductor current needs a path. That leaves two states. With the upper switch on, the switch node is at $$V_{high}$$; with the lower switch on, it is at zero.

The inductor sees the difference between the switch node and the output. Its current rises in the first state and falls in the second, and it never stops.

## The duty cycle sets the average

![Above, the switch-node voltage as a rectangle between zero and 24 V with its average at 12 V; below, the inductor current as a small triangle around 2.5 A](../../../assets/power-electronics/switching-cell/c1-duty.svg)

*Figure 3. Switch-node voltage and inductor current at a duty cycle of 50 %. On the AIPE website the duty cycle can be changed.*

The share of the period $$T$$ for which the upper switch is on is the duty cycle $$D$$. The switch node is then a rectangle with the average

$$
\bar{v}_{sw} = D\,V_{high}
$$

Inductor and capacitor form a low-pass filter. It lets the average through and holds back the rectangle's alternating part, so the output is a nearly constant voltage that the duty cycle sets.

## Balance gives the ratio and the ripple

![Above, the inductor voltage: plus 12 V for half the period and minus 12 V for the other half, the two areas equal. Below, the inductor current rising from 2.3 A to 2.7 A and falling back](../../../assets/power-electronics/switching-cell/c1-balance.svg)

*Figure 4. Volt-second balance of the inductor over one period.*

In steady state the inductor current repeats, so the volt-seconds of the two states cancel. With the output voltage taken as constant:

$$
(V_{high} - V_{low})\,D\,T
$$

$$
{} = V_{low}\,(1 - D)\,T
$$

$$
\Rightarrow\quad V_{low} = D\,V_{high}
$$

The first state alone gives the ripple of the current, peak to peak:

$$
\Delta i_L = \frac{(V_{high} - V_{low})\,D\,T}{L}
$$

Charge balance of the capacitor says that the average inductor current is the load current. The capacitor takes only the ripple: for half a period this is a triangle of height $$\Delta i_L/2$$ and base $$T/2$$, and its charge moves the voltage by $$\Delta i_L/(8 f C)$$, peak to peak.

## Who carries the current

![Above, the current of the upper switch: a piece of the inductor current during the first half of each period. Below, the current of the lower switch during the second half. Both average 1.25 A](../../../assets/power-electronics/switching-cell/c1-currents.svg)

*Figure 5. The currents of the two switch positions.*

Each switch carries the inductor current while it is on. With $$I_L$$ the average inductor current, the upper switch has the average $$D\,I_L$$ and the lower one $$(1 - D)\,I_L$$. While the ripple is small, their RMS values are $$\sqrt{D}\,I_L$$ and $$\sqrt{1 - D}\,I_L$$.

The current of the upper switch is the current drawn from the source. It is chopped, while the output current is smooth. With no loss in the cell, $$V_{high}\,D\,I_L = V_{low}\,I_L$$: power in equals power out.

## The other way: boost

![The same circuit with a 12 V source at the right, behind the inductor, and capacitor and load at the left between the rails at 24 V; an arrow shows power flowing from right to left](../../../assets/power-electronics/switching-cell/c1-boost.svg)

*Figure 6. The cell with source and load exchanged.*

Nothing in the balance says which port is the source. Put the source at the low-voltage port and the load at the other, and the same equation reads

$$
V_{high} = \frac{V_{low}}{1 - D_{low}}
$$

with $$D_{low} = 1 - D$$ the duty cycle of the lower switch. The inductor current now flows towards the higher voltage: this is the boost converter. With two switches that conduct both ways, the cell passes power in either direction.

## With a sine: a half-bridge leg

![A rectangular voltage between plus and minus 400 V whose pulses are wide in the first half of the period and narrow in the second, and a sine through it with a peak of 334.7 V](../../../assets/power-electronics/switching-cell/c1-half-bridge.svg)

*Figure 7. The switch-node voltage of a leg whose duty cycle follows a sine.*

The duty cycle need not stay constant. Let it swing slowly around one half: counted from the lower rail as before, the average of the switch node swings around half of $$V_{high}$$, which is now called the DC link voltage. Counted from the middle of the link instead, it alternates:

$$
\bar{v}_{sw} - \tfrac12 V_{high} = \left(D - \tfrac12\right) V_{high}
$$

The cell is then one leg of an inverter, a half-bridge. Its load returns to the middle of the link or to a second leg.

## Worked example

The cell with 24 V at its high-voltage port and a duty cycle of 0.5 at 100 kHz, with 150 μH, 100 μF and a load of 4.8 Ω.

1. Output: 0.5 × 24 V = 12 V, so the load takes 2.5 A and 30 W.
2. Ripple of the inductor current: (24 − 12) V × 5 μs/150 μH = 0.4 A.
3. Ripple of the capacitor voltage: $$\Delta i_L/(8 f C)$$ = 5 mV.
4. Each switch: average 1.25 A and RMS value 1.77 A. The average of the upper one is the current from the source.
5. Read as a boost stage: 12 V in at the low-voltage port, the same duty cycles, 24 V out.
6. As a leg on an 800 V link whose duty cycle swings between 0.0816 and 0.9184: counted from the middle of the link, the average of the switch node has a peak of (0.9184 − 0.5) × 800 V = 334.7 V.

A calculation on ideal elements, not a measurement. The switches conduct both ways when on; a cell with a diode in one position stops conducting at light load, which [Buck converter fundamentals](buck-converter-fundamentals.md) treats.

## Try it

```sh
python labs/power-electronics/switching_cell.py
python labs/power-electronics/switching_cell.py --duty 0.25
python labs/power-electronics/switching_cell.py --inductance 47e-6 --no-simulation
```

The script needs only Python and uses no AIPE tool. It compares its balances with the time-stepping simulation of `labs/power-electronics/buck_switching.py`, which uses neither balance, and says so when that part is skipped. Predict first: at a duty cycle of 0.25, is the ripple of the inductor current larger or smaller than at 0.5?

## Check yourself

1. A cell has 48 V at its high-voltage port and a duty cycle of 0.25. What is the output voltage?
2. The same cell has 100 μH and switches at 200 kHz. What is the ripple of the inductor current?
3. It delivers 5 A. What are the average currents of the upper and the lower switch?
4. Read as a boost stage with 12 V in, what must the duty cycle of the lower switch be for 48 V out?
5. Why must the two switches never be on together, and never off together?

<details><summary>Answers</summary>

1. 0.25 × 48 V = 12 V.
2. $$T$$ = 5 μs, so the upper switch is on for 1.25 μs: (48 − 12) V × 1.25 μs/100 μH = 0.45 A.
3. Upper: 0.25 × 5 A = 1.25 A. Lower: 0.75 × 5 A = 3.75 A.
4. $$48 = 12/(1 - D_{low})$$ gives $$D_{low}$$ = 0.75.
5. Both on shorts the source through the two switches. Both off leaves the inductor current without a path, and the inductor raises the voltage until it finds one. In a real cell a diode across each switch gives it that path during the short dead time.

</details>

## Where AIPE uses this

The three legs of the inverter that [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) models are three such cells, and the 334.7 V of step 6 is the bridge voltage of [Sine-triangle PWM](../ac-dc-and-dc-ac/sine-triangle-pwm.md). The same package sizes single buck and boost stages in continuous conduction (`aipe_electrical.analysis.dcdc`), which the lab of [the boost converter](boost-converter-fundamentals.md) compares itself with. The lab of this lesson uses no AIPE tool and is checked against the repository's switched simulation.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on steady-state converter analysis.
- J. G. Kassakian, D. J. Perreault, G. C. Verghese and M. F. Schlecht, *Principles of Power Electronics*, 2nd edition, Cambridge University Press, 2023: the chapters on the form and function of switching converters.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Feedback, loop gain and stability margins](../../foundations/signals/feedback-loop-gain-and-stability-margins.md). Next: [The steady-state equivalent circuit: conversion ratio with losses](steady-state-equivalent-circuit-and-efficiency.md).
