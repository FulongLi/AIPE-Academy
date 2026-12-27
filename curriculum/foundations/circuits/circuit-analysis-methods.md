# Node, mesh and equivalent-circuit methods

> Module: `f.dc-circuits` · DC circuits, lesson 2 · Level: beginner · Suggested time: 55 minutes · Lab: `labs/foundations/circuit_methods.py`

Kirchhoff's laws solve any circuit, but written down without a plan they give more equations than anyone wants. This lesson gives two plans, node analysis and mesh analysis, and one idea that often makes both unnecessary: seen from two terminals, a network is one source and one resistor.

## What you will be able to do

- Solve a resistor network by node analysis, and say when mesh analysis is the shorter route.
- Replace a network seen from two terminals by its Thevenin or Norton equivalent, and find the voltage across any load.
- Use superposition for voltages and currents, and say why it fails for power.

## The key picture

![Two circuits that each end in two open terminals: a divider made of a source and two resistors, and beside it one source with one resistor in series, which behaves in the same way at the terminals; in both the upper terminal is marked plus](../../../assets/foundations/dc-circuits/d2-equivalent.svg)

*Figure 1. The divider of the previous lesson, 24 V and two resistors of 2.4 Ω, and its equivalent, 12 V behind 1.2 Ω.*

## Node analysis

![A source feeds a resistor R1; at node A a resistor R2 goes down to the lower wire; a resistor R3 leads on to node B, where the load goes down to the lower wire, which carries a ground symbol](../../../assets/foundations/dc-circuits/d2-nodes.svg)

*Figure 2. The divider feeds the load of 4.8 Ω through a wire of 1.2 Ω.*

Choose one node as the reference and call its voltage zero; here it is the lower wire. A node tied to the reference by a source is already known. Two remain, $$v_\mathrm{A}$$ and $$v_\mathrm{B}$$.

Write Kirchhoff's current law at each, every current counted as leaving the node through a resistor:

$$
\frac{v_\mathrm{A} - V}{R_1} + \frac{v_\mathrm{A}}{R_2} + \frac{v_\mathrm{A} - v_\mathrm{B}}{R_3} = 0
$$

$$
\frac{v_\mathrm{B} - v_\mathrm{A}}{R_3} + \frac{v_\mathrm{B}}{R_\mathrm{L}} = 0
$$

The second equation gives $$v_\mathrm{A} = 1.25\,v_\mathrm{B}$$; put into the first, it leaves $$v_\mathrm{B}$$ = 8 V and so $$v_\mathrm{A}$$ = 10 V.

## Mesh analysis

![The network of Figure 2 with four arrows in each of its two windows that go once round clockwise: the mesh current i1 in the window between the source and R2, and the mesh current i2 in the window between R2 and the load](../../../assets/foundations/dc-circuits/d2-meshes.svg)

*Figure 3. The network of Figure 2 with its two mesh currents; the four arrows in a window are one current.*

Mesh analysis takes currents as the unknowns. A mesh is a window of the drawing; give each one a current that circulates in it, both clockwise: $$i_1$$ and $$i_2$$. A resistor shared by two meshes, here $$R_2$$, carries their difference.

Write Kirchhoff's voltage law round each mesh:

$$
R_1 i_1 + R_2 (i_1 - i_2) = V
$$

$$
R_2 (i_2 - i_1) + R_3 i_2 + R_\mathrm{L} i_2 = 0
$$

The solution is $$i_1$$ = 5.83 A and $$i_2$$ = 1.67 A. So $$R_2$$ carries $$i_1 - i_2$$ = 4.17 A downwards, and $$R_\mathrm{L} i_2$$ is the same 8 V at B.

The shorter method is the one with fewer unknowns: count the node voltages that no voltage source fixes, and the mesh currents that no current source fixes. Here it is two against two. A loop of many parts in series is one mesh but many nodes; many branches between two nodes are many meshes but one node equation.

## The Thevenin equivalent

![Two straight lines, voltage against current: the line of the source falls from 12 volts to zero at 10 amperes, the line of the load rises from the origin; they cross at 9.6 volts and 2 amperes, and the rectangle under the crossing is shaded as the power in the load](../../../assets/foundations/dc-circuits/d2-load-line.svg)

*Figure 4. The divider as a source of 12 V behind 1.2 Ω, with a load of 4.8 Ω; on the AIPE website the load can be changed. A heavy load, of few ohms, draws much current and sits near the short-circuit end of the source's line; a light load sits near the open-circuit end.*

Thevenin's theorem says that any network of sources and resistors, seen from two terminals, behaves like one voltage source $$V_\mathrm{Th}$$ in series with one resistor $$R_\mathrm{Th}$$.

$$V_\mathrm{Th}$$ is the open-circuit voltage of the terminals. $$R_\mathrm{Th}$$ is the resistance seen from them with every source set to zero: a voltage source becomes a wire; a current source, which holds its current whatever the voltage across it, becomes a gap. For the divider that is 12 V, and 2.4 Ω in parallel with 2.4 Ω, 1.2 Ω.

Any load $$R_\mathrm{L}$$ then forms a divider with $$R_\mathrm{Th}$$:

$$
v = V_\mathrm{Th}\,\frac{R_\mathrm{L}}{R_\mathrm{Th} + R_\mathrm{L}}
$$

That is why the output sagged in the previous lesson: the divider is a 12 V source with an internal resistance of 1.2 Ω. In Figure 4 the load sits where its own line, $$v = R_\mathrm{L}\,i$$, crosses the line of the source, $$v = V_\mathrm{Th} - R_\mathrm{Th}\,i$$.

The shaded area is the power in the load. It is largest, 30 W, when the load equals $$R_\mathrm{Th}$$; on either side the rectangle is flatter or narrower.

This maximum power transfer tells which load takes the most from a given source, not how a source should be built. At that point the equivalent loses as much as it delivers, an efficiency of 50 %, and the real divider behind it reaches only 16.7 %. Power electronics wants a source resistance far below the load.

## Norton and source transformation

![Two circuits with two open terminals each: a voltage source of 12 volts with a resistor of 1.2 ohms in series, and a current source of 10 amperes with the same resistor across it](../../../assets/foundations/dc-circuits/d2-norton.svg)

*Figure 5. The Thevenin form and the Norton form of the same divider; the arrow of the current source points to the terminal that is plus.*

The Norton equivalent is a current source $$I_\mathrm{N}$$, the short-circuit current of the terminals, with a resistor $$R_\mathrm{N}$$ across it:

$$
I_\mathrm{N} = \frac{V_\mathrm{Th}}{R_\mathrm{Th}}, \qquad R_\mathrm{N} = R_\mathrm{Th}
$$

For the divider that is 10 A beside 1.2 Ω. Both forms show 12 V with nothing connected, drive 10 A through a short circuit, and agree for every load between.

Changing one form into the other is a source transformation; it pays when the parallel resistor can then be combined with other parallel branches.

## Superposition

![A load resistor stands between two sources: 24 volts at the left and 12 volts at the right, each joined to the top of the load through a resistor; the node at the top of the load is at 14.4 volts](../../../assets/foundations/dc-circuits/d2-superposition.svg)

*Figure 6. The load of 4.8 Ω between two sources, 24 V behind $$R_1$$ and 12 V behind $$R_4$$, both of 2.4 Ω.*

With several sources, find the response to each one alone, with the others set to zero, and add. This works because every equation above is linear: no voltage or current is squared.

With 24 V alone, the other source is a wire and $$R_4$$ takes the place of $$R_2$$: the loaded divider of the previous lesson, 9.6 V. With 12 V alone it gives 4.8 V. Together that is 14.4 V.

Power is not linear: $$p = v^2/R_\mathrm{L}$$. Alone, the two sources put 19.2 W and 4.8 W into the load; together it takes 43.2 W. Add voltages and currents, never powers.

## Worked example

The divider of Figure 1 with the load of 4.8 Ω.

1. Open-circuit voltage: no current leaves the terminals, so the two resistors divide 24 V: $$V_\mathrm{Th}$$ = 12 V.
2. Resistance: with the source replaced by a wire, the two resistors of 2.4 Ω are in parallel: $$R_\mathrm{Th}$$ = 1.2 Ω.
3. Check: the short-circuit current is 24 V/2.4 Ω = 10 A, and 12 V/10 A = 1.2 Ω.
4. Load voltage: $$v$$ = 12 V × 4.8 Ω/(1.2 Ω + 4.8 Ω) = 9.6 V, a sag of 2.4 V.
5. Load current and power: 2 A and 19.2 W.
6. By node analysis: $$(v - V)/R_1 + v/R_2$$ $${} + v/R_\mathrm{L} = 0$$ gives the same 9.6 V.
7. Inside: the equivalent resistor would turn 4.8 W into heat, the real divider 124.8 W. An equivalent holds at the terminals only.

A calculation on ideal elements, not a measurement.

## Try it

```sh
python labs/foundations/circuit_methods.py
python labs/foundations/circuit_methods.py --load 1.2
python labs/foundations/circuit_methods.py --wire 0.6 --load 9.6
```

The script needs only Python. It solves the network of Figure 2 by nodes and by meshes and stops if the two disagree.

Predict first: with a load of 1.2 Ω, what are the load voltage and the load power of the divider of Figure 1?

## Check yourself

1. A network shows 9 V at its open terminals and drives 3 A through a short circuit. What are its Thevenin voltage and resistance, and what voltage does a load of 6 Ω see?
2. Give the Norton equivalent of a source of 20 V behind 4 Ω.
3. The load of Figure 2 is removed. What are the voltages of A and B?
4. A circuit has 6 nodes and 3 meshes. One node is the reference, and one is tied to it by a voltage source. How many unknowns does each method have?
5. In Figure 6 the source of 12 V is replaced by one of 24 V. What are the load voltage and the load power?

<details><summary>Answers</summary>

1. $$V_\mathrm{Th}$$ = 9 V and $$R_\mathrm{Th}$$ = 9 V/3 A = 3 Ω. The load sees 9 V × 6 Ω/(3 Ω + 6 Ω) = 6 V.
2. $$I_\mathrm{N}$$ = 20 V/4 Ω = 5 A, with 4 Ω across it.
3. No current flows through $$R_3$$, so B is at the voltage of A, and A is the unloaded divider: both are at 12 V.
4. Node analysis has 6 − 2 = 4 unknown voltages, mesh analysis 3 unknown currents: mesh analysis is the shorter route.
5. Each source alone gives 9.6 V, so together 9.6 V + 9.6 V = 19.2 V. The power is $$v^2/R_\mathrm{L}$$ = (19.2 V)² /4.8 Ω = 76.8 W, not 19.2 W + 19.2 W.

</details>

## Where AIPE uses this

The lesson on [the steady-state equivalent circuit](../../power-electronics/dc-dc-conversion/steady-state-equivalent-circuit-and-efficiency.md) replaces a converter by a DC equivalent circuit with an ideal conversion ratio and its loss elements. 

Circuit simulators solve node equations: where ngspice is installed, the lab of [the inverter's device and DC-link currents](../../power-electronics/ac-dc-and-dc-ac/inverter-device-and-dc-link-currents.md) also runs its circuit there, as an optional check. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. Agarwal and J. H. Lang, *Foundations of Analog and Digital Electronic Circuits*, Morgan Kaufmann, 2005: the chapter on network theorems (the node method, superposition, Thevenin and Norton equivalents).
- J. W. Nilsson and S. A. Riedel, *Electric Circuits*, 11th edition, Pearson, 2019: the chapter on techniques of circuit analysis.
- MIT 6.002 — Circuits and Electronics (Spring 2007), https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [DC circuit fundamentals: voltage, current, power and the circuit laws](dc-circuit-fundamentals.md). Next: [Rates, areas and first-order equations](../mathematics/rates-areas-and-first-order-equations.md).
