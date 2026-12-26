# Electric and magnetic fields, flux and induction

> Module: `f.electromagnetism` · Electricity and magnetism, lesson 1 · Level: beginner · Suggested time: 50 minutes · Lab: `labs/foundations/fields_and_induction.py`

The circuit laws of a capacitor and an inductor say what happens at their terminals. This lesson looks inside: what lies between the plates, what happens in the core, and why a coil answers a voltage with a slope of current.

## What you will be able to do

- Find the electric field between two plates, and the magnetic field strength that a winding produces in a core.
- Go from field strength to flux density, flux and the flux linkage of a coil.
- Explain the inductor law and the voltage ratio of two windings with Faraday's law.

## The key picture

![Above, a voltage of plus 12 V for 5 microseconds and minus 12 V for the next 5; below, the flux linkage of the coil, which rises by 60 microvolt-seconds and falls back](../../../assets/foundations/fields-and-magnetics/m1-linkage.svg)

*Figure 1. The inductor of the small converter, 150 μH, with +12 V and then −12 V across it.*

The earlier lesson called the area under the voltage of an inductor its volt-seconds. That area is the change of the flux linkage of the coil: the magnetic flux in its core times its number of turns. Volt-second balance says that the flux returns to where it began.

## An electric field is voltage per distance

![Two flat plates with arrows from the upper to the lower one, and two bars that compare a field of 80 volts per micrometre with the 300 that the dielectric withstands](../../../assets/foundations/fields-and-magnetics/m1-plates.svg)

*Figure 2. Two plates 10 μm apart with 800 V between them, and a dielectric that withstands 300 V/μm (assumed, describes no product).*

A voltage between two conductors fills the space between them with an electric field $$E$$, in volts per metre. Between two flat plates at a distance $$d$$, away from their edges, the field is the same everywhere:

$$
E = \frac{V}{d}
$$

Here that is 80 V/μm. The insulating material between the plates, the dielectric, has to withstand this field, and that decides how thin it may be. A capacitor is two such plates: its capacitance grows with their area $$A$$ and falls with their distance, $$C = \varepsilon A/d$$, where $$\varepsilon$$ is a property of the dielectric.

## A current makes a magnetic field

![A ring-shaped core with a winding on its left side and a dashed circle through the middle of the ring, the closed path along which the field strength is 500 amperes per metre](../../../assets/foundations/fields-and-magnetics/m1-ring.svg)

*Figure 3. A ring core with a winding of 20 turns that carries 2.5 A; the path through the core is 100 mm long. The arrows show the current and the direction of the field it makes.*

A current surrounds itself with a magnetic field, whose strength $$H$$, in amperes per metre, follows from Ampère's law. Along a closed path on which the field strength is the same everywhere, as in the ring, field strength times length equals the current that passes through the surface the path encloses. A winding of $$N$$ turns takes its current $$i$$ through that surface $$N$$ times, so

$$
H\,l = N\,i
$$

with $$l$$ the length of the path. The product $$N\,i$$ is counted in ampere-turns. In the ring of the figure, $$H$$ = 20 × 2.5 A/100 mm = 500 A/m.

## From field strength to flux

![Two straight lines from the origin: a steep one for the core that reaches 0.375 tesla at 500 amperes per metre, and one for air that stays on the axis](../../../assets/foundations/fields-and-magnetics/m1-permeability.svg)

*Figure 4. Flux density against field strength, for the core and for air.*

What a field strength produces depends on the material. The flux density $$B$$, in tesla (T), is

$$
B = \mu\,H
$$

where $$\mu$$ is the permeability of the material. For air it is $$\mu_0$$ = 1.257 μH/m, and core materials have hundreds or thousands of times that, which is why inductors are wound on cores. The core here has 597 times the permeability of air (assumed, describes no product): 500 A/m give 0.375 T in it and 0.63 mT in air.

Flux density times the cross-section $$A$$ of the core is the flux, $$\Phi = B\,A$$, in webers (Wb). One weber is one volt-second, and one tesla is one weber per square metre.

## Faraday's law

![Two triangular curves of the same shape over one period: the flux in the core above and the current of the winding below](../../../assets/foundations/fields-and-magnetics/m1-flux-current.svg)

*Figure 5. Flux in the core and current of the winding over one period of the converter.*

A flux that changes induces a voltage in every turn around it. For a coil of $$N$$ turns that all enclose the same flux:

$$
v = N\,\frac{\mathrm{d}\Phi}{\mathrm{d}t} = \frac{\mathrm{d}\lambda}{\mathrm{d}t}
$$

The product $$\lambda = N\,\Phi$$ is the flux linkage, in volt-seconds. In a linear core the flux is proportional to the current, so $$\lambda = L\,i$$, and Faraday's law becomes $$v = L\,\mathrm{d}i/\mathrm{d}t$$, the circuit law of the inductor. Following the chain from $$i$$ to $$\lambda$$ gives the inductance of the ring, $$L = N^2 \mu A/l$$.

The current is counted into the terminal whose voltage is counted positive, as in the earlier lesson. Flux is counted positive in the direction in which a positive current drives it: fingers of the right hand along the current in the turns, thumb along the flux. A positive voltage then makes the flux rise.

Physics books write this law with a minus sign, which is the same statement with the voltage counted the other way round. The induced voltage opposes the change of current that causes it. This is Lenz's law, the reason an inductor resists a change of its current.

## Two windings on one core

![A dashed rectangular voltage of plus and minus 12 V of a winding of 20 turns, and the smaller rectangular voltage of plus and minus 6 V of a second winding of 10 turns](../../../assets/foundations/fields-and-magnetics/m1-turns.svg)

*Figure 6. A second winding on the core of a winding of 20 turns that has ±12 V; on the AIPE website the number of its turns can be changed.*

Put a second winding on the same core. Ideally the same flux passes through every turn of both, so every turn gets the same voltage, here 0.6 V. The voltages of the two windings are therefore in the ratio of their turns, with a sign that depends on the sense in which each is wound:

$$
\frac{v_2}{v_1} = \frac{N_2}{N_1}
$$

This is a transformer. It passes no DC: a constant voltage would make the flux rise for ever, so the volt-seconds of each winding have to balance over a period. Currents and the real transformer follow in [The transformer in a converter: model and design](../../power-electronics/isolated-and-resonant/transformer-design-for-converters.md).

## Worked example

The inductor of the small converter, 150 μH, on a ring core without a gap: 20 turns, a cross-section of 50 mm² and a path of 100 mm (assumed, describes no product). The lab chooses the permeability with which this ring has 150 μH: 597 times that of air.

1. Flux linkage: 12 V for 5 μs change $$\lambda$$ by 60 μV·s.
2. Flux: $$\Delta\Phi = \Delta\lambda/N$$ = 3 μWb.
3. Flux density: $$\Delta B = \Delta\Phi/A$$ = 60 mT.
4. Current: $$\Delta i = \Delta\lambda/L$$ = 0.4 A, the ripple of the converter.
5. At the average current of 2.5 A: $$H = N\,i/l$$ = 500 A/m and $$B = \mu\,H$$ = 0.375 T.
6. Energy: $$\tfrac12 L i^2$$ = 469 μJ. The lab finds the same from the field, $$\tfrac12 B H$$ times the core volume.

A calculation on an ideal linear core, not a measurement. A real core material would be near its limit at this flux density: see the next lesson.

## Try it

```sh
python labs/foundations/fields_and_induction.py
python labs/foundations/fields_and_induction.py --turns 40
python labs/foundations/fields_and_induction.py --secondary-turns 60
```

The script needs only Python. The numbers of this lesson stand in `electric_field`, `core`, `energy` and `two_windings`.

Predict first: with 40 turns on the same ring and the same inductance, what happens to the swing of the flux density?

## Check yourself

1. 400 V lie across a film that is 5 μm thick. What is the electric field in it?
2. A winding of 50 turns carries 0.2 A on a ring whose path is 80 mm long. What is the field strength in the ring?
3. A core with a cross-section of 80 mm² has a flux density of 0.25 T. What is the flux, and what is the flux linkage of a coil of 40 turns on it?
4. 24 V lie across a coil of 12 turns for 4 μs. By how much do the flux and, with a cross-section of 80 mm², the flux density change?
5. A transformer has 100 turns on its primary winding and 25 on its secondary. The primary voltage is a rectangle of ±48 V. What is the secondary voltage, and why can the primary not be connected to a constant voltage?

<details><summary>Answers</summary>

1. $$E = V/d$$ = 400 V/5 μm = 80 V/μm.
2. $$H = N\,i/l$$ = 50 × 0.2 A/80 mm = 125 A/m.
3. $$\Phi = B\,A$$ = 0.25 T × 80 mm² = 20 μWb, and $$\lambda = N\,\Phi$$ = 40 × 20 μWb = 800 μV·s.
4. The flux linkage changes by 24 V × 4 μs = 96 μV·s, so the flux by 96 μV·s/12 = 8 μWb and the flux density by 8 μWb/80 mm² = 0.1 T.
5. $$v_2 = v_1 N_2/N_1$$ = ±48 V × 25/100 = ±12 V. A constant voltage would make the flux rise without end. No core can carry ever more flux, and the next lesson shows that the current then runs away.

</details>

## Where AIPE uses this

The inductor of [the switching cell](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.md) is the one of this lesson, and its volt-second balance says that the flux of its core repeats. The next lesson designs that inductor on a core with an air gap.

See [Inductor design step by step](../../power-electronics/magnetics-design/inductor-design-step-by-step.md) and [Core loss and winding loss](../../power-electronics/magnetics-design/core-loss-and-winding-loss.md). No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- D. Halliday, R. Resnick and J. Walker, *Fundamentals of Physics*, 10th edition, Wiley, 2013: the chapters on electric fields, capacitance, magnetic fields due to currents, and induction and inductance.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on basic magnetics theory.
- MIT 8.02 — Physics II: Electricity and Magnetism (Spring 2007), https://ocw.mit.edu/courses/8-02-physics-ii-electricity-and-magnetism-spring-2007/
- MIT 6.013 — Electromagnetics and Applications (Fall 2005), https://ocw.mit.edu/courses/6-013-electromagnetics-and-applications-fall-2005/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Numerical integration of circuit equations](../computation/numerical-integration-of-circuit-equations.md). Next: [Diodes and transistors as switches](../electronics/diodes-and-transistors-as-switches.md).
