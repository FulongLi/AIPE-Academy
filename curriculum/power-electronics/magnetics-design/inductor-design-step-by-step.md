# Inductor design step by step

> Module: `pe.magnetics` · Magnetics design, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/inductor_design.py`

The switching cell asked for an inductance and said nothing about how to make it. This lesson makes it: turns, an air gap and a wire on a given core, and the checks that show it will work.

## What you will be able to do

- Choose the number of turns from the peak current and the flux density the core material allows.
- Set the air gap for the inductance, and say what the gap does to the current at which the core saturates.
- Choose the wire, and check the fill of the window, the copper loss and the temperature rise.

## The key picture

![Section through a core of two E-shaped halves with a winding on the centre leg, an air gap in the centre leg and a dashed path of the flux around one window](../../../assets/power-electronics/magnetics/i1-core.svg)

*Figure 1. An inductor in section: core, winding, air gap and the path of the flux. Assumed core, not to scale.*

A current $$i$$ in $$N$$ turns drives a magnetic flux $$\Phi = N\,i/\mathcal{R}$$ around the core. The reluctance $$\mathcal{R}$$ is to the flux what a resistance is to a current. Here it has two parts in series, the core and the gap:

$$
\mathcal{R} = \frac{l_e}{\mu_0\,\mu_r\,A_e} + \frac{l_g}{\mu_0\,A_e}, \qquad L = \frac{N^2}{\mathcal{R}}
$$

Here $$A_e$$ is the cross-section of the core, $$l_e$$ the length of the path in it, $$l_g$$ the length of the gap and $$\mu_r$$ the relative permeability of the material. The assumed core has a path of 80 mm and a relative permeability of 2000. It is the core on which [Magnetic circuits, inductance and saturation](../../foundations/electromagnetism/magnetic-circuits-and-inductance.md) sketched this inductor; here it is designed completely.

Three things are to be chosen: $$N$$, $$l_g$$ and the wire.

## Turns: stay below saturation

![A straight line of flux density against current that flattens at the saturation flux density, with a marked point at the peak current of the design on a dashed design limit](../../../assets/power-electronics/magnetics/i1-flux.svg)

*Figure 2. Flux density in the core against the inductor current for the finished design.*

The flux density is the flux per area, $$B = \Phi/A_e$$. All turns link the flux, so that $$N\,\Phi = L\,i$$ and

$$
B = \frac{L\,i}{N\,A_e}
$$

A core material saturates: above a certain flux density, 0.35 T for the assumed material, it is no better than air. The design limit is set below that, and the flux density at the largest current the inductor will see must stay under it:

$$
N \ge \frac{L\,I_{pk}}{B_{design}\,A_e}
$$

The inductance and the peak current are given, so this fixes the least number of turns for a core. More turns than that cost copper and gain little here.

## Gap: set the inductance

![Two curves against the gap length: the inductance falls steeply and then slowly, the saturation current rises in a straight line; a marker on each shows the chosen gap](../../../assets/power-electronics/magnetics/i1-gap.svg)

*Figure 3. Inductance and saturation current against the air gap with the turns of the design. On the AIPE website the gap can be changed.*

With the turns fixed, an ungapped core would give far too much inductance and would saturate at a small current. The gap adds reluctance until the inductance is the one asked for:

$$
l_g = \mu_0\,A_e\left(\frac{N^2}{L} - \frac{l_e}{\mu_0\,\mu_r\,A_e}\right)
$$

A wider gap lowers the inductance and raises the saturation current in the same measure. The energy $$\tfrac{1}{2}L\,i^2$$ that the inductor must store sits mostly in the gap, not in the material.

## Wire: fit it into the window

![A rectangular winding window drawn to scale with round wires in two layers at one side, filling about a quarter of the area](../../../assets/power-electronics/magnetics/i1-window.svg)

*Figure 4. The winding window with the turns of the design, to scale.*

The copper cross-section follows from the RMS current and a current density $$J$$ that the cooling allows, here 5 A/mm²:

$$
A_{wire} = \frac{I_{rms}}{J}
$$

The turns must fit into the window, here 16 mm by 3.2 mm, with their insulation and the coil former, so that the copper can take only part of the area. The length of the wire, 50 mm for a mean turn, and its cross-section give the winding resistance and with it the copper loss.

The loss times a thermal resistance, assumed as 30 K/W for this component, is the temperature rise. [Thermal networks and heat-sink selection](../losses-and-thermal/thermal-networks-and-heatsink-selection.md) shows where such a figure comes from.

## What saturation looks like

![Inductor current over one switching period: a small triangle as a dashed line, and a solid line that runs just below it except for a sharp peak in the middle of the period](../../../assets/power-electronics/magnetics/i1-saturation.svg)

*Figure 5. Inductor current of the cell with a load above the saturation current of the inductor.*

When the current passes the saturation current, the inductance collapses to that of an air coil. The same voltage then drives the current up many times faster, and it peaks within the same switching period. This is why the largest current that can occur decides the turns, and not the rated one.

## Worked example

The inductor of the switching cell: 150 μH for an average current of 2.5 A with a peak-to-peak ripple of 0.4 A. The core is assumed, with a cross-section of 50 mm² and a design limit of 0.27 T; it describes no product.

1. Peak current: 2.7 A.
2. Turns: 30, which puts the peak current exactly at the design limit.
3. Gap: 0.34 mm. The core then saturates at 3.50 A.
4. Wire: a diameter of 0.80 mm. The turns lie in two layers and their copper fills 29 % of the window.
5. Checks: a winding resistance of 69 mΩ, a copper loss of 0.43 W and a temperature rise of 13.0 K.

These are results of a reluctance model without fringing at the gap, not a measurement. The core loss is left for the next lesson.

## Try it

```sh
python labs/power-electronics/inductor_design.py
python labs/power-electronics/inductor_design.py --current 3.5
python labs/power-electronics/inductor_design.py --gap 0.6e-3
```

The script needs only Python and uses no AIPE tool. It takes the current and the ripple from the lab of the switching cell and checks that the designed gap returns the inductance asked for.

Predict first: the same core is to carry an average current of 3.5 A. Do the turns, the gap and the copper loss rise or fall?

## Check yourself

1. A core has a cross-section of 100 mm². An inductor of 200 μH must carry a peak current of 5 A at no more than 0.25 T. How many turns does it need at least?
2. The reluctance of the core is negligible. Which gap gives that inductance with 40 turns?
3. At which current does this inductor reach a saturation flux density of 0.35 T?
4. The gap is doubled and the turns stay. What happens to the inductance and to the saturation current?
5. Why is the wire sized by the RMS current and the turns by the peak current?

<details><summary>Answers</summary>

1. 200 μH × 5 A/(0.25 T × 100 mm²) = 40 turns.
2. The gap is μ₀ A N²/L = 1.2566 μH/m × 100 mm² × 1600/200 μH = 1.01 mm.
3. The flux density is proportional to the current: 5 A × 0.35/0.25 = 7.0 A.
4. With a negligible core reluctance the inductance halves and the saturation current doubles. The energy the inductor can store doubles.
5. Heating follows the square of the current averaged over time, which is the RMS value. Saturation happens at an instant, so the largest instantaneous current counts.

</details>

## Where AIPE uses this

[AIPE Magnetics Design](https://github.com/AIPE-Labs/AIPE-Magnetics-Design/tree/v0.8.0) designs inductors from the cores and materials of the AIPE Magnetics Database. Release v0.8.0 was installed for this lesson and its `design inductor` command was run on a catalogue material. For a required inductance and current it evaluates the catalogue cores one by one, chooses turns and gap for each, estimates core loss and winding loss and ranks the candidates by loss.

It needs a catalogue core and material, so it cannot be given the assumed core of this lesson, and its result was not compared with the numbers here. It does not narrow the list to cores of a suitable size first, and it is not a thermal or a manufacturing model.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapters on basic magnetics theory and inductor design.
- W. G. Hurley and W. H. Wölfle, *Transformers and Inductors for Power Electronics*, Wiley, 2013: inductor design.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Dead time, Miller turn-on and protection](../practical-design/dead-time-miller-turn-on-and-protection.md). Next: [Core loss and winding loss](core-loss-and-winding-loss.md).
