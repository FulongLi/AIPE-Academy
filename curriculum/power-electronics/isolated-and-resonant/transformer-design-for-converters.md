# The transformer in a converter: model and design

> Module: `pe.isolated` · Isolated converters, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/transformer_design.py`

A transformer lets a converter change voltage by a fixed ratio and separates its two sides. It is built from the same core, window and wire as an inductor, but it is asked to do the opposite: to pass energy on and to store as little of it as possible.

## What you will be able to do

- Model a transformer by a turns ratio, a magnetising inductance and a leakage inductance.
- Find the flux density from the voltage, its duration and the turns, and choose the turns between core loss and copper loss.
- Say what sets the leakage inductance and why a converter cares about it.

## The key picture

![Placeholder for a diagram still to be drawn, an equivalent circuit seen from the primary: a leakage inductance in series, a magnetising inductance in parallel, and an ideal transformer with the turns ratio](../../../assets/power-electronics/magnetics/t1-model.svg)

*Figure 1. Three elements describe a transformer in a converter. The diagram waits for the drawing kit of this repository; until then the panel names its parts.*

An ideal transformer with $$N_1$$ primary and $$N_2$$ secondary turns scales voltage by $$n = N_1/N_2$$ and current by its inverse. A real one adds two inductances.

The magnetising inductance $$L_m$$ lies across the primary: it carries the current that sets up the flux in the core. The leakage inductance $$L_\sigma$$ lies in series: it stands for the flux that links one winding and not the other.

## The voltage fixes the flux

![Two periods of a square-wave primary voltage and, below it, a triangular flux density that rises while the voltage is positive and falls while it is negative](../../../assets/power-electronics/magnetics/t1-flux.svg)

*Figure 2. Primary voltage and flux density in the core.*

The flux in the core is the integral of the voltage across a winding, divided by its turns. The load does not enter. For a square wave of amplitude $$V$$ and frequency $$f$$ the flux density is a triangle with the peak

$$
\hat{B} = \frac{V}{4\,N_1\,A_e\,f}
$$

where $$A_e$$ is the cross-section of the core. The volt-seconds, voltage times time, of one half period must return in the next, or the flux drifts towards saturation.

## Two currents in the primary

![Above, a small triangular magnetising current; below, a primary current that is a square wave with a slight slope on its top](../../../assets/power-electronics/magnetics/t1-currents.svg)

*Figure 3. Magnetising current and primary current over two periods.*

The triangle of flux needs a triangle of current in $$L_m$$, with the peak

$$
\hat{I}_m = \frac{V}{4\,L_m\,f}
$$

The primary carries this magnetising current on top of the load current of the secondary divided by $$n$$. A core without a gap gives a large $$L_m$$ and a small magnetising current, which is what a transformer wants. An inductor wants the gap, because it must store energy.

## Turns: core loss against copper loss

![Three curves against the number of primary turns: core loss falls, copper loss rises, and their sum has a flat minimum; a marker shows the chosen turns](../../../assets/power-electronics/magnetics/t1-turns.svg)

*Figure 4. Losses of the transformer against the primary turns. On the AIPE website the number of turns can be changed.*

The turns ratio is given by the voltages, the number of turns is not. Few turns mean a large flux density and a large core loss. Many turns mean a small flux density, but a longer and, in the same window, thinner wire.

The total is lowest where the two losses are of similar size, and the minimum is flat.

In a transformer at 100 kHz the loss, not saturation, usually limits the flux density.

## Leakage: the field between the windings

![A winding window to scale with the primary above the secondary, and below it the magnetic field across the window: rising through the primary, level in the space between the windings, falling through the secondary](../../../assets/power-electronics/magnetics/t1-window.svg)

*Figure 5. The window with both windings, and the field across it per ampere of primary current.*

The currents of the two windings oppose each other, so that their fields cancel in the core and add in the space between them. The energy of that field is the leakage inductance. For two layer windings of thickness $$a_1$$ and $$a_2$$ at a distance $$d$$, in a window of height $$h_w$$, its long side in the figure, and with a mean turn length $$l_w$$:

$$
L_\sigma = \mu_0\,N_1^2\,\frac{l_w}{h_w}\left(d + \frac{a_1 + a_2}{3}\right)
$$

Leakage delays every reversal of the current and stores energy that the switches must take up. Some converters are built around it: in a dual active bridge it sets the power.

## Worked example

A transformer from a square wave of 24 V at 100 kHz to 12 V and 30 W, on the ungapped core of the inductor lessons. Core and material are assumed and describe no product.

1. Turns: 12 on the primary, where the total loss is lowest, and half as many on the secondary.
2. Flux density: a peak of 83 mT.
3. Magnetising inductance: 434 μH, so the magnetising current peaks at 0.14 A, beside a load current of 1.25 A seen from the primary.
4. Losses: 0.18 W in the core and 0.25 W in the copper, together 0.43 W and a temperature rise of 12.8 K.
5. Leakage inductance: 0.58 μH seen from the primary.

These are results of models with an assumed core and material, not a measurement. The copper loss counts the harmonics of the square-wave current. Insulation between the windings is not designed here, and it takes window area that this example gives to copper.

## Try it

```sh
python labs/power-electronics/transformer_design.py
python labs/power-electronics/transformer_design.py --primary-turns 16
python labs/power-electronics/transformer_design.py --spacing 0.6e-3
```

The script needs only Python and uses no AIPE tool. It finds the leakage inductance twice, from the formula above and from the energy of the field in the window, and checks that the two agree.

Predict first: the primary gets 16 turns instead of 12. Which loss falls, which rises, and what happens to the leakage inductance?

## Check yourself

1. A square wave of 48 V at 50 kHz feeds a core of 100 mm². The flux density is to stay at 0.15 T. How many primary turns does that need?
2. The magnetising inductance of that winding is 1.6 mH. What is the peak of the magnetising current?
3. The turns ratio is 4 and the secondary delivers 8 A. Which load current flows in the primary?
4. A transformer has a leakage inductance of 2 μH. Both windings get twice the turns in the same geometry. What is the leakage inductance now?
5. Why does the load not change the flux in the core?

<details><summary>Answers</summary>

1. 48 V/(4 × 0.15 T × 100 mm² × 50 kHz) = 16 turns.
2. 48 V/(4 × 1.6 mH × 50 kHz) = 0.15 A.
3. 8 A/4 = 2 A.
4. Leakage inductance grows with the square of the turns: 8 μH.
5. The flux follows from the voltage across the winding and its duration. A load current in the secondary is met by an equal and opposite ampere-turn in the primary, so that the two cancel in the core.

</details>

## Where AIPE uses this

[AIPE Magnetics Design](https://github.com/AIPE-Labs/AIPE-Magnetics-Design/tree/v0.8.0) has a transformer design that takes power, frequency, the winding voltages, the shape of the voltage and a limit for the flux density, and a second one that starts from the simulated waveforms of a dual active bridge; its demonstration sizes such a transformer for 10 kW at 100 kHz. Release v0.8.0 was read for this lesson; its transformer design was not run and nothing here was compared with it. It works on the cores and materials of the AIPE Magnetics Database, not on an assumed core.

The article [The SST High-Frequency Transformer: From Volt-Seconds to a Testable Design](https://aipel.co.uk/resources/blog/sst-high-frequency-transformer-design/) on the AIPE website takes the same steps for a much larger transformer, and adds what this lesson leaves out: flux offset and the insulation between the windings.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapters on basic magnetics theory and on transformer design.
- W. G. Hurley and W. H. Wölfle, *Transformers and Inductors for Power Electronics*, Wiley, 2013: transformer design and leakage inductance.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Core loss and winding loss](../magnetics-design/core-loss-and-winding-loss.md). Next on the AIPE website: [Flyback Converter: From Zero to Everything](https://aipel.co.uk/resources/blog/flyback-converter-from-zero-to-everything/).
