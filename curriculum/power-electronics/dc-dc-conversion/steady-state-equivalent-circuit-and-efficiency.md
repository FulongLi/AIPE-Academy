# The steady-state equivalent circuit: conversion ratio with losses

> Module: `pe.topologies` · Converter fundamentals and topologies, lesson 2 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/converter_equivalent_circuit.py`

The two balances of the first lesson gave a conversion ratio that no real converter quite reaches. Put the resistance of the inductor and of the switches into the same balances, and the answer can be read as a small DC circuit.

## What you will be able to do

- Replace a converter in steady state by a DC circuit: an ideal transformer with the conversion ratio, and a resistance in series.
- Read the output voltage and the efficiency off that circuit, in both directions of power flow.
- Explain why the boost direction has a largest conversion ratio, and find it.

## The key picture

![A DC circuit in a row: a source at the high-voltage port, an ideal transformer for DC whose ratio is the duty cycle, one resistor in series, and a load at the low-voltage port](../../../assets/power-electronics/dc-dc-steady-state/e1-circuit.svg)

*Figure 1. The switching cell in steady state: an ideal transformer for DC and one series resistor.*

An ideal transformer for DC is not a part that can be bought. It is a way of drawing what the balances say: the voltage is multiplied by $$D$$, the duty cycle of the upper switch, the current is divided by it, and no power is lost on the way.

## Resistance in the balance

![Four bars in two pairs: 12 V without loss and a little less with loss in the buck direction, 24 V and a little less in the boost direction, the missing piece marked on top](../../../assets/power-electronics/dc-dc-steady-state/e1-budget.svg)

*Figure 2. Output voltage without and with loss, in both directions.*

Let the inductor have the resistance $$R_L$$ and each switch the on-resistance $$R_{on}$$. The inductor current $$I$$ always passes the inductor and one of the two switches, so in both states it meets the same series resistance $$r = R_L + R_{on}$$. Volt-second balance, with that drop included, reads

$$
D\,V_{high} = V_{low} + r\,I
$$

Here $$V_{high}$$ and $$V_{low}$$ are the voltages of the two ports, and the left side is the average of the switch node, as before. The resistance takes $$r\,I$$ of it, and the low-voltage port gets the rest. Charge balance is unchanged.

## Buck direction: a source with a small resistance

![A straight line that starts at 12 V with no load current and falls evenly as the current grows, with a dashed horizontal line at 12 V above it](../../../assets/power-electronics/dc-dc-steady-state/e1-loadline.svg)

*Figure 3. Output voltage of the buck direction against load current.*

With a load $$R$$ at the low-voltage port, $$I = V_{low}/R$$ and

$$
V_{low} = D\,V_{high}\,\frac{R}{R + r}
$$

Seen from the load, the stage is a source of $$D\,V_{high}$$ with $$r$$ behind it. The same current flows on both sides of the resistor, so the efficiency is the voltage that arrives over the voltage that was sent:

$$
\eta = \frac{R}{R + r}
$$

It depends on the load and not on the duty cycle, because both switches have the same resistance here.

## Boost direction: a ceiling

![Two curves against the duty cycle of the lower switch: a dashed one that climbs without limit and a solid one that follows it, bends over at a ratio between 5 and 6 and falls to zero](../../../assets/power-electronics/dc-dc-steady-state/e1-ceiling.svg)

*Figure 4. Conversion ratio of the boost direction against the duty cycle of the lower switch, marked at 0.5. On the AIPE website the duty cycle can be changed.*

Now the source is at the low-voltage port and a load $$R_h$$ at the other. The current flows the other way, so the drop changes sides: $$V_{low} = (1 - D_{low})\,V_{high} + r\,I$$, with $$D_{low} = 1 - D$$ the duty cycle of the lower switch. Charge balance at the high-voltage port says $$(1 - D_{low})\,I = V_{high}/R_h$$, and together they give

$$
V_{high} = \frac{V_{low}}{1 - D_{low}} \cdot \frac{1}{1 + \dfrac{r}{(1 - D_{low})^2 R_h}}
$$

The first factor is the ideal ratio. The second is below one, and it shrinks as the duty cycle rises, because the current grows faster than the voltage. The ratio therefore has a largest value,

$$
\left(\frac{V_{high}}{V_{low}}\right)_{max} = \frac{1}{2}\sqrt{\frac{R_h}{r}}
$$

reached where $$1 - D_{low} = \sqrt{r/R_h}$$. Beyond it more duty cycle gives less voltage. A controller that answers a low output with more duty cycle must be kept away from that region.

## Efficiency, read off the circuit

![Efficiency against the duty cycle of the lower switch: a curve that starts near 100 per cent, falls slowly, then steeply, and passes 50 per cent where the ratio has its ceiling; a dashed horizontal line near 97 per cent is the buck direction](../../../assets/power-electronics/dc-dc-steady-state/e1-efficiency.svg)

*Figure 5. Efficiency of both directions against the duty cycle of the lower switch.*

The second factor of the boost ratio is the efficiency itself:

$$
\eta = \frac{1}{1 + \dfrac{r}{(1 - D_{low})^2 R_h}}
$$

Seen from the high-voltage port, $$r$$ appears divided by $$(1 - D_{low})^2$$, as any resistance does through a transformer. At the ceiling this reflected resistance equals the load, and it takes as much power as the load gets. A practical design stays far below that point.

The circuit holds conduction loss only. Switching loss is not a resistance in the path of the inductor current; [Estimating conduction and switching loss](../losses-and-thermal/conduction-and-switching-loss-estimation.md) adds it later.

## Worked example

The cell of the first lesson: 24 V at the high-voltage port, a duty cycle of 0.5 and a load of 4.8 Ω. The inductor has 0.1 Ω and each switch 0.05 Ω; both values are assumed and describe no product.

1. Series resistance: 0.1 Ω + 0.05 Ω = 0.15 Ω.
2. Buck direction: 12 V without loss; with loss 12 V × 4.8/(4.8 + 0.15) = 11.64 V, at 2.42 A.
3. Efficiency: 4.8/(4.8 + 0.15) = 97.0 %.
4. Boost direction, 12 V in at the same duty cycle with a load of 19.2 Ω: 23.27 V instead of 24 V. The efficiency is again 97.0 %.
5. To reach 24 V in the boost direction, the lower switch needs a duty cycle of 0.516.
6. Ceiling of the boost direction: a ratio of 5.66, at an efficiency of 50 %.

A model with assumed resistances, not a measurement.

## Try it

```sh
python labs/power-electronics/converter_equivalent_circuit.py
python labs/power-electronics/converter_equivalent_circuit.py --inductor-resistance 0.4
python labs/power-electronics/converter_equivalent_circuit.py --duty 0.2 --no-simulation
```

The script needs only Python. It checks the circuit against the periodic steady state of the switched cell with the same resistances, found without either balance. With AIPE Electrical Design installed it also compares its buck losses with that tool's estimate; without it, it says which part it skipped.

Predict first: with 0.4 Ω in the inductor, is the ceiling of the boost ratio higher or lower?

## Check yourself

1. A buck stage has 48 V in, a duty cycle of 0.25, a series resistance of 0.2 Ω and a load of 2 Ω. What is its output voltage?
2. What is its efficiency?
3. A boost stage has a load of 50 Ω and a series resistance of 0.5 Ω. What is its largest conversion ratio?
4. At that ratio, what share of the input power reaches the load?
5. Why does the equivalent circuit hold no element for switching loss?

<details><summary>Answers</summary>

1. 0.25 × 48 V × 2/(2 + 0.2) = 10.91 V.
2. 2/(2 + 0.2) = 90.9 %.
3. $$\tfrac12\sqrt{50/0.5}$$ = 5.
4. 50 %: at the ceiling the series resistance, seen from the load, equals the load.
5. The circuit comes from the two balances, which hold the voltages and currents of the two states. Switching loss arises during the transitions between them, which the balances leave out, and it grows with the switching frequency. It is added as a separate power, not as a resistor in the path of the current.

</details>

## Where AIPE uses this

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/models.md) has a first-order loss estimate for a buck stage: conduction loss in the two switches and in the inductor, and an overlap estimate of the switching loss. Installed from its release tag and given the output voltage and current of this lab, and with its rise and fall times set to zero, it returns the same conduction loss and the same 97.0 %. It does not feed the loss back into the output voltage, and it has no such estimate for the boost direction.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on steady-state equivalent circuit modelling, losses and efficiency.
- J. G. Kassakian, D. J. Perreault, G. C. Verghese and M. F. Schlecht, *Principles of Power Electronics*, 2nd edition, Cambridge University Press, 2023: the chapters on DC-DC converters.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [The switching cell: buck, boost and the half-bridge](switching-cells-and-steady-state-balance.md). Next written lesson: [The ideal switch and the devices that approximate it](../devices-and-components/the-ideal-switch-and-real-devices.md).
