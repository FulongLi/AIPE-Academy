# From schematic to prototype: a bring-up plan

> Module: `pe.practical` · Practical design, lesson 1 of 6 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/practice_bring_up.py`

A prototype that is switched on at full voltage for the first time tests everything at once, with all the energy the circuit can hold. This lesson orders the first power-up into steps and writes down, before each step, what should be seen and what stops the test.

## What you will be able to do

- Order the first power-up of a converter into stages, each of which adds one thing.
- Write the expected observation of a step as a number with a tolerance band and a stop condition.
- Say how much energy a fault can release at a step, and how long a temperature needs before it is read.

## The key picture

![Two staircases over eleven steps: the DC-link voltage rises from 48 volts to 800 volts in stages 2 and 3 while the power stays at zero, then the power rises to 10 kilowatts in four steps of stage 4; the stored energy written at the voltage steps grows from about half a joule to about 150 joules](../../../assets/power-electronics/prototype-and-measurement/p1-staircase.svg)

*Figure 1. The plan for the 10 kW inverter of the earlier modules: voltage first, power last; a plan from a model.*

Stage 0 is done without power: polarity, short circuits, fitted values. Stage 1 powers only the auxiliary supply, at an assumed 24 V. Every gate must then swing between +18 V and −4 V with 150 ns of dead time, and the auxiliary supply should draw 0.36 A.

Stage 2 adds an extra-low DC-link voltage, stage 3 raises it, stage 4 raises the power. Each step adds one thing, so a surprise has one cause.

AIPE has no laboratory. This lesson prepares for the laboratory and does not replace it or its safety instruction. The step levels are **assumed**; the applicable safety rules and the laboratory's own rules decide what counts as safe.

## Write the expectation before the power

![Expected supply current at six DC-link voltages inside a shaded tolerance band, with a dashed line of the current limit above the band; the current is 65 milliamperes at 48 volts, falls to a minimum near 400 volts and is 24 milliamperes at 800 volts](../../../assets/power-electronics/prototype-and-measurement/p1-expectation.svg)

*Figure 2. Expected supply current of stages 2 and 3, its band and the current limit; a model result.*

A reading means something only against a number written down beforehand. Each observation gets three values: the expected one, a tolerance band, and a limit that ends the step.

In stages 2 and 3 the far ends of the three phase inductors are joined, and the bridge circulates a test current of 5.67 A peak, a quarter of rated. No power leaves, so the DC supply delivers only the loss $$P_{loss}$$ in W, and its current at the DC-link voltage $$V_{dc}$$ in V is

$$
I_{supply} = \frac{P_{loss}}{V_{dc}}
$$

The loss comes from the [loss lessons](../losses-and-thermal/loss-breakdown-and-efficiency-curves.md). At 48 V it is mostly conduction, and the supply should deliver 65 mA; at 800 V only 24 mA. A reading outside the band stops the test, and the deviation is explained before the next step.

## Start where a fault releases little energy

![Stored energy against DC-link voltage on logarithmic axes: a straight rising line with the six voltage steps marked, the step at 48 volts just above a dashed line at 0.49 joules that one device withstands in a short circuit, the step at 800 volts about three hundred times higher](../../../assets/power-electronics/prototype-and-measurement/p1-energy.svg)

*Figure 3. Energy stored in the DC link at each voltage step; on the AIPE website the step can be changed.*

At the first power-up no protection has yet been shown to work. What a fault can release is then what the circuit holds. A DC link of capacitance $$C$$ in F at the voltage $$V_{dc}$$ stores the energy

$$
E = \tfrac{1}{2}\,C\,V_{dc}^{2}
$$

With an assumed 470 μF that is 0.54 J at 48 V. It is of the size of the 0.49 J a device takes in the 3 μs it withstands a short circuit at full voltage ([protection](dead-time-miller-turn-on-and-protection.md)). At 800 V the link holds 150.4 J, 278 times as much.

Afterwards the supply feeds the fault; its current limit, set just above the band, keeps that power to 4.7 W at 48 V.

## The overshoot follows the current

![Turn-off overshoot against switched current for two DC-link voltages: at 800 volts it grows from about 6 volts at a quarter of the rated current to about 42 volts at the rated current; at 48 volts it is about 12 volts and about 37 volts](../../../assets/power-electronics/prototype-and-measurement/p1-overshoot.svg)

*Figure 4. Turn-off overshoot against the switched current at the lowest and the full voltage; a model result.*

When a switch turns off, the falling current induces a voltage in the loop inductance $$L_\sigma$$ in H, on top of the DC-link voltage:

$$
\Delta v = L_\sigma\,\frac{\mathrm{d}i}{\mathrm{d}t}
$$

It follows the switched current far more than the voltage: at the rated current the model gives 37.1 V at 48 V and 41.6 V at 800 V. At the test current the two differ more, 12.3 V against 5.8 V.

So the layout is judged early: since 48 V can drive the rated current through the inductors, the device sees only 85.1 V. At 800 V the same current gives 841.6 V, against an assumed limit of 960 V.

## Wait before reading a temperature

![Heat-sink and junction temperature over thirty minutes, climbing in four steps of power; dots mark the readings at the end of each step, one more dot a minute after the last step lies far below the settled value, and a dashed line marks the design limit of 150 degrees Celsius above both curves](../../../assets/power-electronics/prototype-and-measurement/p1-wait.svg)

*Figure 5. Heat-sink and junction temperature over the power steps of stage 4; a model result.*

After a power step the heat sink moves from its old temperature $$T_0$$ to its new one $$T_\infty$$ with its time constant $$\tau$$, assumed 150 s in the lab of the [thermal lessons](../losses-and-thermal/transient-thermal-design.md):

$$
T(t) = T_\infty - (T_\infty - T_0)\,e^{-t/\tau}
$$

A reading taken too early is too low. In a laboratory at an assumed 25 °C the sink shows 71.1 °C one minute after the step to full power; it settles at 88.8 °C. The plan waits 449 s, until only a twentieth of the step is still to come.

The junction is estimated from the sink temperature and the loss: 95.5 °C once settled at full power, below the design limit of 150 °C. The design lessons reckon with 40 °C ambient and get 113.2 °C.

## Worked example

Stage 2 of the plan: the DC link at 48 V, 470 μF, the test current circulating. Step levels, band and limit are **assumed** and taken from no standard.

1. Stored energy: ½ × 470 μF × (48 V)² = 0.54 J, of the size of the 0.49 J one device withstands.
2. Loss at 5.67 A peak: 3.1 W, nearly all of it conduction and winding resistance.
3. Expected supply current: 3.1 W / 48 V = 65 mA.
4. Band of 20 % either side: 52 mA to 78 mA. Current limit at 1.5 times the expectation: 98 mA.
5. Expected peak across a device at turn-off: 48 V + 12.3 V = 60.3 V.
6. Stop if the supply limits, if a current leaves its band, or if the peak is higher than expected.

Model results that a measurement must confirm, not a measurement.

## Try it

```sh
python labs/power-electronics/practice_bring_up.py
python labs/power-electronics/practice_bring_up.py --test-current 0.5
python labs/power-electronics/practice_bring_up.py --c-link 1e-3
python labs/power-electronics/practice_bring_up.py --v-start 24
```

The script needs only Python. Under `cross_check` it compares its switching loss with the fit of the loss lessons and says what it skipped: no AIPE tool computes these expectations, and nothing was measured. Predict first: with twice the test current, does the expected supply current at 48 V double, or more?

## Check yourself

1. A DC link of 1 mF is charged to 600 V. How much energy does it store?
2. The expected supply current of a step is 40 mA, the band is 20 % either side and the limit is 1.5 times the expectation. The supply shows 52 mA. What happens?
3. A commutation loop has 30 nH, and the current falls at 2 A/ns. What peak does the device see on a 600 V DC link?
4. A heat sink has a time constant of 200 s. How long until a twentieth of a step is left, and how much of the step is seen after 100 s?
5. Why is the expected supply current in Figure 2 larger at 48 V than at 400 V?

<details><summary>Answers</summary>

1. ½ × 0.001 F × (600 V)² = 180 J.
2. The band runs from 32 mA to 48 mA and the limit is 60 mA. The supply has not limited, but the reading is outside the band: the test stops and the deviation is explained before the next step.
3. 30 nH × 2 A/ns = 60 V of overshoot, so 660 V.
4. 200 s × ln 20 = 599 s, about ten minutes. After 100 s the sink has done 1 − e^(−0.5) = 39 % of the step.
5. The current is the same, so conduction and winding loss are the same, and they dominate at low voltage. The supply delivers that loss at a lower voltage, so it needs more current; the switching and core loss that grow with voltage are still small at 400 V.

</details>

## Where AIPE uses this

No AIPE tool writes a bring-up plan, and none has energised hardware. A plan can take its currents from [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) and its temperatures from [AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md).

[AIPE Workflows](https://github.com/AIPE-Labs/AIPE-Workflows/blob/v0.5.1/README.md) keeps its experimental and hardware gates at "not run", because no measurement exists. The [buck converter article](https://aipel.co.uk/resources/blog/buck-converter-from-zero-to-everything/#bench) gives the order of first checks on a small converter.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the part on practical converter design considerations.

This lesson is not safety or compliance guidance. Previous: the stage outline [Magnetics and practical design](../../05-practical-design/README.md). Next: [Current and voltage sensing](current-and-voltage-sensing.md), then [Probing switching waveforms](probing-switching-waveforms.md) and [Measuring efficiency and loss](measuring-efficiency-and-loss.md).
