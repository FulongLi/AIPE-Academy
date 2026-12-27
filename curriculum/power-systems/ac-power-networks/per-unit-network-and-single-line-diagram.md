# The network in per unit: from single-line diagram to impedance diagram

> Module: `ps.per-unit` · Per-unit system, lesson 1 of 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-systems/ps_per_unit.py`

A network has more than one voltage level, and its elements arrive with data of different kinds: ohms, per cent of a rating, a fault level. This lesson turns one small network into a single circuit in per unit, the form in which every later lesson of the course computes.

## What you will be able to do

- Read a single-line diagram: buses, transformer, cables, load, generator, converter and breakers.
- Bring every element of a network to one common base and draw its per-unit impedance diagram.
- Find the impedance between the source and a bus, and say what a tap away from the nominal ratio leaves in the diagram.

## The key picture

![A single-line diagram from top to bottom: the grid feeds bus 1 at 11 kV; through a breaker and the transformer T1 it feeds bus 2 at 400 V; from bus 2 hang a generator set behind an open breaker, cable A to bus 3 with a load, and cable B to bus 4 with a converter](../../../assets/power-systems/ac-power-networks/ps01-single-line.svg)

*Figure 1. The course network as a single-line diagram: every lesson of Power Systems computes with it.*

A single-line diagram draws one line for the three phases of a balanced network. A thick bar is a busbar, or bus: a node where elements meet. A small square is a circuit breaker, two circles are a transformer with the connection of each winding inside, a slim rectangle is a cable and an arrow is a load.

This is the course network. All its parameters are representative and assumed: it describes no real site, and what is computed from it is a model result, not a measurement.

Each element comes with the data its kind is given by. The grid has a fault level, the transformer a rating and an impedance in per cent, the cables have ohms, and the generator set has reactances on its own rating.

## One base power, one base impedance for each voltage

![Three logarithmic scales of impedance one above the other: per unit, ohms at 400 V and ohms at 11 kV. The transformer stands at one place on all three: 0.04 per unit, 0.064 ohms and 48.4 ohms](../../../assets/power-systems/ac-power-networks/ps01-bases.svg)

*Figure 2. One position, three scales: a per-unit impedance and what it is in ohms at each voltage level.*

The reference lesson [Three-phase system fundamentals](three-phase-fundamentals.md) gave the rule. Choose one base power $$S_b$$, in VA, for the whole network, and a base voltage $$V_b$$, line-to-line and in V, for each voltage level, in the ratio of the transformer. Base impedance $$Z_b$$, in Ω, and base current $$I_b$$, in A, follow:

$$
Z_b = \frac{V_b^2}{S_b}, \qquad I_b = \frac{S_b}{\sqrt{3}\,V_b}
$$

Here $$S_b$$ is 100 kVA, with 11 kV and 400 V. So $$Z_b$$ is 1210 Ω at 11 kV and 1.60 Ω at 400 V. A per-unit impedance $$z$$ is the value $$Z$$ in ohms divided by the base of its level:

$$
z = \frac{Z}{Z_b}
$$

The impedance of the transformer, 0.04 pu, is 48.4 Ω seen from 11 kV and 0.064 Ω seen from 400 V: one number for both sides.

## From an element's own rating to the common base

![Five rows on a logarithmic scale, each with an arrow from the value on the element's own rating to the value on 100 kVA: the grid moves far to the left, the transformer stays, the three reactances of the generator set move a little to the right](../../../assets/power-systems/ac-power-networks/ps01-common-base.svg)

*Figure 3. Each element on its own base power and on the common base.*

A transformer or a machine states its impedance $$z_r$$ in per unit of its own rating $$S_r$$. Where its rated voltage is the base voltage, its impedance on the common base is

$$
z = z_r\,\frac{S_b}{S_r}
$$

A smaller machine is a larger impedance on the same base. A grid is given by its fault level $$S_k$$: the power $$\sqrt{3}\,V I$$ of a three-phase short circuit at nominal voltage. On $$S_k$$ as base its impedance, taken as a pure reactance, is 1 pu, so on the common base it is

$$
x_{grid} = \frac{S_b}{S_k}
$$

## The impedance diagram

![A circuit from top to bottom: a source of 1 per unit, the grid reactance, bus 1, the transformer impedance, bus 2, then cable A to bus 3 and the load, and cable B to bus 4 and the converter; no transformer symbol is left](../../../assets/power-systems/ac-power-networks/ps01-impedance-diagram.svg)

*Figure 4. The course network as one circuit in per unit, one phase of the star equivalent.*

Every element is now $$r + jx$$ on one base, and the transformer is a series impedance between bus 1 and bus 2. Its loss at rated current is 1 % of its rating, which is its resistance: 0.01 pu. Its reactance follows from $$x = \sqrt{z^2 - r^2}$$.

Impedances in series add, so the impedance from the source to a bus is a sum along the path.

The generator set is on standby and stands in no path here; when it runs, its reactance joins bus 2.

The cable is mostly resistance and the transformer mostly reactance. At bus 3 the resistance of the path is larger than its reactance, which is usual at low voltage and the reverse of a transmission network.

## How much the grid matters

![Two stacked bars on one scale: the resistance from the source to bus 3, made of the transformer and cable A, and the reactance, made of the grid, the transformer and cable A; the part of the grid is small](../../../assets/power-systems/ac-power-networks/ps01-shares.svg)

*Figure 5. Resistance and reactance from the source to bus 3, by element. On the AIPE website the fault level of the grid can be changed.*

The fault level of the grid is the value a designer knows least well. With 5 MVA the grid has 0.0200 pu, with 100 MVA it has 0.0010 pu. The impedance from the source to bus 3 moves only from 0.1196 pu to 0.1080 pu.

Seen from the load, the transformer and the cable decide. A stronger grid changes little at the end of a long low-voltage cable.

## What a tap leaves in the diagram

![A circuit from left to right: bus 1, an ideal transformer with the ratio 0.975 to 1, the transformer impedance, bus 2](../../../assets/power-systems/ac-power-networks/ps01-tap.svg)

*Figure 6. One tap step below the nominal ratio: an ideal transformer stays in front of the impedance.*

The transformer symbol vanished because the two base voltages are in the ratio of its turns. A tap changer alters the turns of the 11 kV winding, here in steps of 2.5 %. Away from the nominal position the ratios no longer match, and an ideal transformer with a ratio close to one stays in the diagram.

One step down leaves 0.975 pu of the turns. With bus 1 at 1 pu and without load, bus 2 then stands at 1.0256 pu.

## Worked example

The course network on a base of 100 kVA; every value is assumed.

1. Base impedance at 400 V: 1.60 Ω.
2. Cable A, 0.128 + j0.032 Ω, divided by that base: 0.08 + j0.02 pu.
3. The generator set has a transient reactance of 0.25 pu on its 60 kVA. On the common base that is 0.417 pu.
4. The grid, 20 MVA: j0.005 pu.
5. The transformer is rated at the base power, so its values stay: 0.01 + j0.0387 pu.
6. From the source to bus 3 the grid, the transformer and cable A add up to 0.09 + j0.0637 pu. The magnitude is 0.110 pu, or 0.176 Ω at 400 V.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_per_unit.py
python labs/power-systems/ps_per_unit.py --grid-fault-level 5e6
python labs/power-systems/ps_per_unit.py --tap -1 --no-sweep
```

The script needs only Python. It converts every element twice, by the base impedance and by the change of base, and compares its paths with the running design in `labs/power-systems/network_design.py`.

Predict first: the second command makes the grid four times weaker. Which of the impedances to the four buses changes most in proportion?

## Check yourself

1. A transformer of 250 kVA has an impedance of 5 %. What is it in per unit on 100 kVA?
2. What are the base impedance and the base current at 11 kV on 100 kVA, and how many ohms is the grid's reactance there?
3. Cable B is 200 m of the same cable as cable A. Find its per-unit impedance and the impedance from the source to bus 4.
4. Why does the transformer symbol vanish from the per-unit diagram, and when does it not?
5. The fault level of the grid falls from 20 MVA to 10 MVA. By how much does the magnitude of the impedance from the source to bus 3 grow?

<details><summary>Answers</summary>

1. $$0.05 \times 100/250$$ = 0.02 pu.
2. $$11\,000^2/100\,000$$ = 1210 Ω and $$100\,000/(\sqrt{3} \times 11\,000)$$ = 5.249 A. The grid's j0.005 pu is 6.05 Ω.
3. Half of cable A: 0.04 + j0.01 pu. With the grid and the transformer: 0.05 + j0.0537 pu, a magnitude of 0.0734 pu.
4. The base voltages of the two sides are in the ratio of the turns, so the ideal transformer has the ratio 1 : 1 in per unit. With a tap away from the nominal position, or a transformer whose ratio differs from the ratio of the bases, an ideal transformer with a ratio close to one stays.
5. The grid's reactance doubles to j0.01 pu, and the sum becomes 0.09 + j0.0687 pu: 0.1132 pu against 0.1103 pu, 2.7 % more.

</details>

## Where AIPE uses this

No AIPE tool builds a per-unit network yet. The course network of this lesson is the running design of Power Systems: `labs/power-systems/network_design.py` holds every one of its numbers once, and each lab of the course imports them from there.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

This lesson builds on [Three-phase system fundamentals](three-phase-fundamentals.md). Next: [Lines and cables: resistance, reactance and voltage drop](lines-and-cables.md).
