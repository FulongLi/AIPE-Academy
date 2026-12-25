# DC circuit fundamentals: voltage, current, power and the circuit laws

> Module: `f.dc-circuits` · DC circuits, lesson 1 · Level: beginner · Suggested time: 50 minutes · Lab: `labs/foundations/dc_circuits.py`

Every circuit of this course, however large, obeys the few rules of this lesson. It follows one small circuit, the load of the course's small converter and the source that must feed it, and ends with the question the whole course answers.

## What you will be able to do

- Mark a voltage and a current with reference directions and tell whether an element takes or delivers power.
- Find the voltages, currents and powers of a small resistor circuit with Ohm's law and Kirchhoff's two laws.
- Explain why a resistive divider cannot make 12 V from 24 V efficiently.

## The key picture

![A circuit with one loop: a source of 12 volts on the left, a resistor of 4.8 ohms on the right, an arrow for the current of 2.5 amperes along the upper wire, and a plus and a minus sign at the two ends of the resistor](../../../assets/foundations/dc-circuits/d1-loop.svg)

*Figure 1. The load of the small converter: 12 V across 4.8 Ω.*

## Voltage across, current through

![A resistor and a source, each with a plus sign at its upper terminal and an arrow into that terminal; so counted, the resistor has a positive current and takes power, the source has a negative current and delivers power](../../../assets/foundations/dc-circuits/d1-directions.svg)

*Figure 2. The same reference marks on the resistor and on the source of Figure 1.*

A voltage $$v$$, in volts (V), is measured across an element, between its two terminals: the energy each unit of charge gives up on the way from one terminal to the other. A current $$i$$, in amperes (A), flows through an element: it is the charge that passes per second.

Neither has a sign until a reference direction is chosen. Mark one terminal with a plus sign: $$v$$ is positive when that terminal is the higher one. Draw an arrow: $$i$$ is positive when charge flows along it.

This course draws the arrow into the terminal marked plus. That is the passive sign convention, and with it the power, in watts (W),

$$
p = v\,i
$$

is positive when the element takes energy and negative when it delivers energy. The resistor of Figure 1 takes 30 W. The source, marked the same way, has a current of −2.5 A and a power of −30 W: it delivers what the resistor takes.

## Ohm's law

![Two straight lines through the origin, voltage against current, a steeper one for 4.8 ohms and a flatter one for 2.4 ohms; a dot at 2.5 amperes and 12 volts, and the rectangle under it shaded as the power](../../../assets/foundations/dc-circuits/d1-ohm.svg)

*Figure 3. Voltage against current for 4.8 Ω and for 2.4 Ω.*

A resistor ties its voltage to its current. With the passive sign convention,

$$
v = R\,i
$$

where $$R$$ is the resistance in ohms (Ω). The load of the small converter has 4.8 Ω, so 12 V across it drive 2.5 A.

Put Ohm's law into $$p = v\,i$$:

$$
p = R\,i^2 = \frac{v^2}{R}
$$

This is never negative: a resistor only takes, and what it takes becomes heat. The load takes 30 W, the shaded area of Figure 3.

## Kirchhoff's two laws

![A source of 24 volts feeds a resistor R1; behind it, at a marked node, a resistor R2 and a load resistor stand side by side. Arrows show 6 amperes arriving at the node and 4 amperes and 2 amperes leaving it](../../../assets/foundations/dc-circuits/d1-kirchhoff.svg)

*Figure 4. A source of 24 V, two resistors of 2.4 Ω and the load of 4.8 Ω.*

A point where wires meet is a node. Charge does not pile up there, so the currents that arrive equal those that leave: Kirchhoff's current law. In Figure 4, 6 A arrive through $$R_1$$, and 4 A and 2 A leave.

Round any closed loop, add the voltages, rises positive and drops negative. The sum is zero, because a charge that returns to its start has gained no energy: Kirchhoff's voltage law. Round the loop of the source, $$R_1$$ and $$R_2$$, the rise of 24 V equals the drops of 14.4 V and 9.6 V.

Neither law is about resistors: they are the bookkeeping of charge at a node and of energy round a loop.

## Series, parallel and the divider

![Two horizontal bars: the output voltage of the divider, 9.6 volts, short of a dashed mark at 12 volts; and the power from the source, 144 watts, of which a small part reaches the load and the rest is lost in the two resistors](../../../assets/foundations/dc-circuits/d1-divider.svg)

*Figure 5. The divider of Figure 4 with its load of 4.8 Ω: the output voltage, and where the power of the source goes; on the AIPE website the load can be changed.*

Resistors in series carry the same current, and their resistances add. Resistors in parallel share the same voltage, and their conductances $$1/R$$ add:

$$
R_\mathrm{series} = R_1 + R_2, \qquad R_\mathrm{parallel} = \frac{R_1 R_2}{R_1 + R_2}
$$

Two resistors in series divide a voltage $$V$$:

$$
v_\mathrm{out} = V\,\frac{R_2}{R_1 + R_2}
$$

Two equal resistors of 2.4 Ω turn 24 V into 12 V, but only while nothing is connected. A load lies in parallel with $$R_2$$ and makes the lower part smaller: with 4.8 Ω the output sags to 9.6 V.

And the divider wastes: 120 W without any load. With the load, 144 W leave the source and 19.2 W arrive, an efficiency of 13.3 %.

Smaller resistors sag less but waste more. Whatever their values, the upper one drops the other 12 V at no less than the load current, so it loses at least as much as the load receives.

A resistive divider cannot make 12 V from 24 V efficiently; [a switching cell](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.md) can, and this course leads there.

## Real sources

![Inside a dashed outline, an ideal source of 24 volts in series with a resistor of 0.2 ohms; two terminals lead to a block that stands for a load drawing 2.5 amperes; the voltage between the terminals is 23.5 volts](../../../assets/foundations/dc-circuits/d1-source.svg)

*Figure 6. A source of 24 V with an internal resistance of 0.2 Ω (assumed, describes no product) that delivers 2.5 A.*

The sources so far were ideal: they hold their voltage whatever the current. A real source sags under load, as the divider does, only far less, and is modelled as an ideal source $$V$$ in series with an internal resistance $$R_\mathrm{i}$$:

$$
v = V - R_\mathrm{i}\,i
$$

Here $$i$$ is the current the load draws, counted out of the plus terminal, as is usual for a source. With 0.2 Ω, a load that draws 2.5 A sees 23.5 V.

Two points fix this line. With nothing connected, $$i = 0$$ and the terminals show the open-circuit voltage, 24 V. With the terminals joined by a wire, $$v = 0$$ and the short-circuit current $$V/R_\mathrm{i}$$ flows, 120 A.

## Worked example

The divider of Figure 4: 24 V, two resistors of 2.4 Ω, and the load of 4.8 Ω.

1. Without load: the two resistors in series are 4.8 Ω, so 24 V drive 5 A. The output is 12 V, and the source delivers 120 W.
2. With the load: $$R_2$$ and the load in parallel are 1.6 Ω.
3. The output: $$v_\mathrm{out}$$ = 24 V × 1.6 Ω/(2.4 Ω + 1.6 Ω) = 9.6 V.
4. The currents: (24 V − 9.6 V)/2.4 Ω = 6 A in $$R_1$$, 4 A in $$R_2$$ and 2 A in the load.
5. The powers, each $$v\,i$$: 86.4 W in $$R_1$$, 38.4 W in $$R_2$$ and 19.2 W in the load.
6. The balance: 86.4 W + 38.4 W + 19.2 W = 144 W, the 24 V × 6 A of the source. Efficiency: 19.2 W/144 W = 13.3 %.

A calculation on ideal elements, not a measurement.

## Try it

```sh
python labs/foundations/dc_circuits.py
python labs/foundations/dc_circuits.py balance --r-load 4.8
python labs/foundations/dc_circuits.py balance --r-top 0.24 --r-bottom 0.24 --r-load 4.8
python labs/foundations/dc_circuits.py source --i-load 10
```

The script needs only Python; `power_balance` holds the worked example and `against_load` the steps of Figure 5. It also solves the divider from Kirchhoff's current law and stops if the results differ.

Predict first: with resistors of 0.24 Ω, how far does the output sag, and what does the divider cost?

## Check yourself

1. A resistor of 10 Ω carries 3 A. What are the voltage across it and its power?
2. An element is marked by the passive sign convention. Its voltage is 12 V and its current −2 A. Does it take or deliver power, and how much?
3. At a node, 5 A arrive through one wire and 1.5 A leave through a second. What flows in the third wire, and which way?
4. A divider on 24 V has 3 Ω on top and 1 Ω below. What is its output without load, and with a load of 1 Ω?
5. A source shows 24 V with nothing connected and 23 V when it delivers 4 A. What are its internal resistance and its short-circuit current?

<details><summary>Answers</summary>

1. $$v = R\,i$$ = 10 Ω × 3 A = 30 V, and $$p = v\,i$$ = 30 V × 3 A = 90 W.
2. $$p = v\,i$$ = 12 V × (−2 A) = −24 W. The power is negative, so the element delivers 24 W.
3. What arrives equals what leaves: 5 A − 1.5 A = 3.5 A, leaving the node.
4. Without load: 24 V × 1 Ω/(3 Ω + 1 Ω) = 6 V. With the load, the lower part is 1 Ω in parallel with 1 Ω, 0.5 Ω, and the output is 24 V × 0.5 Ω/(3 Ω + 0.5 Ω) = 3.43 V.
5. The drop inside is 24 V − 23 V = 1 V at 4 A, so $$R_\mathrm{i}$$ = 1 V/4 A = 0.25 Ω. The short-circuit current is 24 V/0.25 Ω = 96 A.

</details>

## Where AIPE uses this

The 4.8 Ω load returns in [Rates, areas and first-order equations](../mathematics/rates-areas-and-first-order-equations.md), and [the switching cell](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.md) makes its 12 V from 24 V with switches, an inductor and a capacitor instead of resistors. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. Agarwal and J. H. Lang, *Foundations of Analog and Digital Electronic Circuits*, Morgan Kaufmann, 2005: the chapters on the circuit abstraction and on resistive networks.
- J. W. Nilsson and S. A. Riedel, *Electric Circuits*, 11th edition, Pearson, 2019: the chapters on circuit variables, circuit elements and simple resistive circuits.
- MIT 6.002 — Circuits and Electronics (Spring 2007), https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous in the course: Quantities, units and engineering estimation (planned, not yet written). Next: [Node, mesh and equivalent-circuit methods](circuit-analysis-methods.md).
