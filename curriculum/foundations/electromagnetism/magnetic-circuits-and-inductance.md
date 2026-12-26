# Magnetic circuits, inductance and saturation

> Module: `f.magnetism` · Magnetism and measurement, lesson 1 · Level: undergraduate · Suggested time: 60 minutes · Lab: `labs/foundations/magnetic_circuits.py`

An inductor is made, not only chosen by its value: so many turns, on such a core, with such a gap. This lesson gives the model for that choice and shows what happens when a core is asked for more flux than it can carry.

## What you will be able to do

- Compute the reluctance of a core and of an air gap, and the inductance of a winding on them.
- Choose turns and gap for a wanted inductance, and check the peak flux density against saturation.
- Say what saturation does to the inductance and to the current of an inductor.

## The key picture

![A rectangular core with a winding on its left limb and a short air gap, marked in yellow, in its right limb; a dashed line round the core is the path of the flux](../../../assets/foundations/fields-and-magnetics/m2-gapped-core.svg)

*Figure 1. The inductor of the small converter on a core with an air gap (assumed, describes no product): 30 turns, a gap of 0.34 mm, 150 μH. The arrows show the current and the direction of the flux it drives.*

## The magnetic circuit

![Two columns that set voltage, current and resistance beside ampere-turns, flux and reluctance; the last row says that a resistance turns energy into heat and a reluctance stores it](../../../assets/foundations/fields-and-magnetics/m2-analogy.svg)

*Figure 2. An electric and a magnetic circuit, quantity by quantity.*

For the ring of the last lesson, Ampère's law and $$\Phi = B\,A$$ combine into one line: the ampere-turns equal the flux times a property of the path.

$$
N\,i = \mathcal{R}\,\Phi, \qquad \mathcal{R} = \frac{l}{\mu A}
$$

$$\mathcal{R}$$ is the reluctance, in amperes per weber, of a piece of the path with length $$l$$, cross-section $$A$$ and permeability $$\mu$$. The line reads like Ohm's law: the ampere-turns, also called the magnetomotive force, drive a flux through a reluctance, and pieces in series add. The likeness ends at energy: a resistance turns energy into heat, a reluctance stores it and gives it back.

## The gap dominates

![Three bars: the reluctance of the core, the much longer bar of the air gap, and the two end to end as their sum](../../../assets/foundations/fields-and-magnetics/m2-reluctances.svg)

*Figure 3. Reluctance of the core, 80 mm long, and of the gap, 0.34 mm long; 1 MA/Wb is a million amperes per weber.*

The core has 2000 times the permeability of air. A cut of 0.34 mm across the core therefore adds 5.36 MA/Wb to the 0.64 MA/Wb of the whole core. The gap now decides the flux, with the permeability of air, which does not saturate and does not differ from one core to the next.

With $$\lambda = N\,\Phi = L\,i$$ the line above gives the inductance:

$$
L = \frac{N^2}{\mathcal{R}}
$$

The energy follows the reluctance: 89 % of $$\tfrac12 L i^2$$ is stored in the gap.

## Flux density sets the limit

![Two falling curves against the gap length: the inductance above, with a line at the 150 microhenries wanted, and the flux density at 2.7 A below, with a line at the saturation of 0.35 tesla](../../../assets/foundations/fields-and-magnetics/m2-gap.svg)

*Figure 4. Inductance, and the flux density a linear core would need at 2.7 A, against the length of the gap, with 30 turns; on the AIPE website the gap can be changed.*

At the peak current $$i_{pk}$$ the flux linkage is $$L\,i_{pk}$$. It is shared by $$N$$ turns and spread over the cross-section $$A$$:

$$
B_{pk} = \frac{L\,i_{pk}}{N\,A}
$$

A core material carries only so much flux density, its saturation flux density $$B_{sat}$$, assumed here as 0.35 T. For a given inductance and peak current, more turns lower $$B_{pk}$$, and the gap then brings the inductance back to the wanted value. Without a gap the same 30 turns would give 1414 μH, and the core would saturate at 0.37 A.

## A core saturates

![A curve that leaves the origin along a straight dashed line, bends away from it and runs flat just below a horizontal dashed line at 0.35 tesla](../../../assets/foundations/fields-and-magnetics/m2-material.svg)

*Figure 5. Flux density against field strength for a core material that saturates at 0.35 T (assumed curve, describes no product).*

So far $$B = \mu\,H$$ was a straight line. A real core follows it only at low flux density: then the curve bends over, and beyond the knee more field strength adds almost no flux. The lab uses a simple smooth curve for this, given in its header.

For an inductor the slope of the curve is what counts. Where the curve flattens, the permeability of the core falls, its reluctance rises, and the inductance $$N^2/\mathcal{R}$$ falls with it. From here on, inductance means the slope of the flux linkage against the current, $$\mathrm{d}\lambda/\mathrm{d}i$$, which is what sets the slope of the current.

## What saturation does to the current

![Above, a current that follows a straight dashed ramp at first and then turns almost vertical; below, the inductance, which sags and then falls to almost nothing](../../../assets/foundations/fields-and-magnetics/m2-runaway.svg)

*Figure 6. The inductor of the worked example with a constant 12 V across it, starting without current.*

Faraday's law still holds: 12 V make the flux linkage rise at a constant rate. While the inductance is 150 μH the current is a straight ramp. In this model the inductance has sagged to 132 μH at the peak current of the design and is down to 75 μH at 3.66 A.

Soon after that only 0.7 μH are left in this model: the core then guides the flux no better than air. The current is at 10 A when the linear ramp would be at 3.5 A, and in a converter that current flows through a switch. This is the picture to remember: an inductor is specified by its inductance and by the current up to which that inductance is there.

## Worked example

The inductor of the small converter: 150 μH with a peak current of 2.7 A. The core (assumed, describes no product) has a cross-section of 50 mm², a path of 80 mm, a relative permeability of 2000 and saturates at 0.35 T.

1. Least turns for $$B_{pk}$$ below saturation: $$N > L\,i_{pk}/(B_{sat} A)$$ = 23.1. Choose 30, for margin.
2. Reluctance needed: $$\mathcal{R} = N^2/L$$ = 6.00 MA/Wb.
3. The core alone has $$l/(\mu A)$$ = 0.64 MA/Wb, so the gap has to add 5.36 MA/Wb.
4. Gap length: $$g = \mathcal{R}_g\,\mu_0 A$$ = 0.34 mm.
5. Peak flux density: $$L\,i_{pk}/(N\,A)$$ = 0.27 T, below 0.35 T. The margin is needed, because the inductance sags before saturation is reached.
6. Of the energy at the peak current, 89 % is in the gap.

A calculation on a model without fringing, leakage or loss, not a measurement.

## Try it

```sh
python labs/foundations/magnetic_circuits.py
python labs/foundations/magnetic_circuits.py --turns 24
python labs/foundations/magnetic_circuits.py --saturation 0.3
```

The script needs only Python. Its output is long because it carries the curves; the numbers of this lesson stand in `design` and `energy`, and in `saturation` under `at_the_peak_current`, `inductance_halved` and `under_constant_voltage`.

It also solves the field equations of core and gap and steps Faraday's law through the saturating core, and compares both with the formulas. Predict first: with 24 turns, does the gap become longer or shorter, and how much margin to saturation is left?

## Check yourself

1. A core has a path of 60 mm, a cross-section of 40 mm² and a relative permeability of 1500. What is its reluctance?
2. A gap of 0.5 mm is cut into that core. What is the reluctance of the gap?
3. A winding of 20 turns sits on a magnetic circuit with a total reluctance of 4 MA/Wb. What is its inductance?
4. That inductor carries a peak current of 3 A, and its core has a cross-section of 40 mm² and saturates at 0.35 T. Is the design sound? What does a winding of 25 turns change, if the gap is adjusted to keep the inductance?
5. Someone closes the gap of an inductor "to get more inductance". What happens in the converter?

<details><summary>Answers</summary>

1. $$\mathcal{R} = l/(\mu A)$$ = 60 mm/(1500 × 1.257 μH/m × 40 mm²) = 0.80 MA/Wb.
2. The same formula with the permeability of air: 0.5 mm/(1.257 μH/m × 40 mm²) = 9.95 MA/Wb, more than twelve times the whole core.
3. $$L = N^2/\mathcal{R}$$ = 400/4 MA/Wb = 100 μH.
4. $$B_{pk} = L\,i_{pk}/(N\,A)$$ = 100 μH × 3 A/(20 × 40 mm²) = 0.375 T, above saturation: not sound. With 25 turns it is 0.30 T. The gap must be made longer, because the reluctance needed rises with $$N^2$$.
5. The inductance at small current rises many times over, but the flux density for a given current rises by the same factor. The core saturates far below the working current, the inductance collapses there, and the current of the converter rises steeply in every period.

</details>

## Where AIPE uses this

The inductor designed here is the one of [the switching cell](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.md): its ripple and its peak current are the inputs of this lesson.

The model leaves out the fringing of the flux around the gap, the leakage flux that misses the core, and the losses in the core and in the winding. They are treated in two lessons of the power-electronics course: [Inductor design step by step](../../power-electronics/magnetics-design/inductor-design-step-by-step.md) and [Core loss and winding loss](../../power-electronics/magnetics-design/core-loss-and-winding-loss.md). No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapters on basic magnetics theory and on inductor design.
- M. K. Kazimierczuk, *High-Frequency Magnetic Components*, 2nd edition, Wiley, 2014: the chapter on the fundamentals of magnetic devices.
- MIT 6.013 — Electromagnetics and Applications (Fall 2005), https://ocw.mit.edu/courses/6-013-electromagnetics-and-applications-fall-2005/
- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Measuring voltage, current and time](../electronics/measuring-voltage-current-and-time.md). Next: [Vectors, matrices and state space](../mathematics/vectors-matrices-and-state-space.md).
