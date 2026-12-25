# Core loss and winding loss

> Module: `pe.magnetics` · Magnetics design, lesson 2 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/magnetic_losses.py`

A magnetic component loses power in two places: in the core, because its flux changes, and in the winding, because it carries current. Both grow quickly with frequency when the flux swing and the current stay the same, and neither follows the rule one would guess first.

## What you will be able to do

- Estimate core loss from a Steinmetz model, for a sinusoidal and for a triangular flux.
- Find the skin depth and say why a winding has a higher resistance for alternating current.
- Add core loss and winding loss to a temperature rise, and say which of them matters in a given component.

## The key picture

![Three parallel rising straight lines on logarithmic axes of loss per volume against flux density, one for each of three frequencies, with two marked points](../../../assets/power-electronics/magnetics/m1-steinmetz.svg)

*Figure 1. Core loss per volume of the assumed material against the amplitude of the flux density.*

A core material turns part of the energy of every flux cycle into heat. Measured loss follows, over a limited range, a power law named after Steinmetz:

$$
P_v = k\,f^{\alpha}\,\hat{B}^{\beta}
$$

$$P_v$$ is the loss per volume, $$f$$ the frequency and $$\hat{B}$$ the amplitude of a sinusoidal flux density. The exponents come from a fit to measurements; here $$\alpha$$ is 1.4 and $$\beta$$ is 2.5.

The assumed material loses 100 kW/m³ at 100 kHz and 100 mT, the reference point of the figure, which fixes $$k$$. With these exponents, doubling the flux density multiplies the loss by 5.66, and doubling the frequency by 2.64.

## The waveform matters

![Five points joined by a falling curve: the ratio of the loss of a triangular flux to that of a sine, against the share of the period in which the flux rises](../../../assets/power-electronics/magnetics/m1-waveform.svg)

*Figure 2. Core loss of a triangular flux over that of a sine of the same amplitude and frequency.*

In a converter the flux is a triangle, not a sine. The improved generalised Steinmetz equation carries the fit over to such waveforms by weighting the rate of change of the flux. For a triangle that rises for the share $$D$$ of the period and swings by $$\Delta B$$ from its lowest to its highest value, it gives

$$
P_v = k_i\,f^{\alpha}\,(\Delta B)^{\beta}\left[D^{\,1-\alpha} + (1-D)^{\,1-\alpha}\right]
$$

with a constant $$k_i$$ that follows from $$k$$, $$\alpha$$ and $$\beta$$. A symmetrical triangle loses a little less than the sine, 0.93 of it. A flux that rises in a tenth of the period and falls slowly loses 1.26 of it.

## Current keeps to the surface

![A straight falling line on logarithmic axes: skin depth against frequency, with a marked point at 100 kHz and a dashed horizontal line at the radius of the wire](../../../assets/power-electronics/magnetics/m1-skin.svg)

*Figure 3. Skin depth of copper at about 100 °C against frequency.*

An alternating current induces eddy currents in its own conductor that push it towards the surface. The current density falls off over the skin depth

$$
\delta = \sqrt{\frac{\rho}{\pi\,f\,\mu_0}}
$$

where $$\rho$$ is the resistivity of the conductor. At 100 kHz the skin depth of copper is 0.24 mm, less than the radius of the wire of the inductor.

## A thicker wire is not always better

![Two curves of loss against wire diameter: a dashed one for direct current that falls steadily, and a solid one for alternating current that has a minimum and rises again](../../../assets/power-electronics/magnetics/m1-diameter.svg)

*Figure 4. Loss of a winding in two layers carrying an alternating current of 2.5 A at 100 kHz. On the AIPE website the wire diameter can be changed.*

In a winding each conductor also lies in the field of all the others, and that field induces eddy currents too. This proximity effect grows with the number of layers and soon outweighs the skin effect. Both are counted in a factor $$F_R$$, the resistance for alternating current over that for direct current:

$$
P_{cu} = I_{dc}^2\,R_{dc} + I_{ac}^2\,F_R\,R_{dc}
$$

$$I_{ac}$$ is the RMS value of the alternating part; only its component at the switching frequency is counted here. A thicker wire lowers $$R_{dc}$$ and raises $$F_R$$. For a purely alternating current there is a best diameter, of the order of the skin depth, and a thicker wire then loses more, not less.

## Adding up

![Three bars: a tall one for the copper loss of the average current and two very small ones for the copper loss of the ripple and for the core loss](../../../assets/power-electronics/magnetics/m1-budget.svg)

*Figure 5. Loss of the inductor of the switching cell by cause.*

Which loss matters depends on what the component carries. The inductor of the cell carries a large average current with a small ripple: its flux barely swings, and its loss is almost all direct-current copper loss. A transformer driven symmetrically has no average current, and there core loss and alternating-current copper loss are the whole budget.

## Worked example

The inductor of the lesson before: 27 turns of 0.80 mm wire with 62 mΩ, carrying 2.5 A with a peak-to-peak ripple of 0.4 A at 100 kHz. Core and material are assumed and describe no product.

1. Flux swing: the ripple moves the flux density by an amplitude of 18.5 mT around its average.
2. Core loss: 1.38 kW/m³ for that symmetrical triangle, in a core volume of 3.0 cm³: 4.1 mW.
3. Ripple in the winding: an RMS value of 0.115 A, at a resistance that the eddy currents raise: 5.5 mW.
4. Average current in the winding: 388 mW.
5. Together 0.40 W. With the thermal resistance of the lesson before that is a temperature rise of 11.9 K.

These are results of models with assumed parameters, not a measurement. A fit of this kind holds only in the range of frequency, flux density and temperature it was made for, and the average flux density is taken to have no effect.

## Try it

```sh
python labs/power-electronics/magnetic_losses.py
python labs/power-electronics/magnetic_losses.py --frequency 400e3
python labs/power-electronics/magnetic_losses.py --wire-diameter 0.5e-3
```

The script needs only Python. It checks that the generalised equation returns the Steinmetz loss for a sine, and that its copper loss is that of the design lab. If AIPE Magnetics Design is installed, it also compares its loss densities with that tool's.

Predict first: the cell switches at 400 kHz with the same inductor, so that its ripple is a quarter. Does the core loss rise or fall?

## Check yourself

1. A material has the exponents of this lesson. The flux density is halved at the same frequency. By which factor does the core loss change?
2. A transformer runs from a fixed voltage. Its frequency is doubled with the same turns, so that the flux density halves. By which factor does its core loss change?
3. The skin depth of a conductor is 0.24 mm at 100 kHz. What is it at 400 kHz?
4. A winding has 50 mΩ for direct current and a factor $$F_R$$ of 4. It carries 3 A of direct current and an alternating current of 0.5 A RMS. What does it lose?
5. Why can a thicker wire lose more with alternating current?

<details><summary>Answers</summary>

1. 0.5 to the power 2.5 = 0.177.
2. 2 to the power 1.4, times 0.5 to the power 2.5 = 2.639 × 0.177 = 0.467. The loss falls to less than half, which is why a higher frequency allows a smaller core.
3. The skin depth falls with the square root of the frequency: 0.24 mm/2 = 0.12 mm.
4. 9 A² × 50 mΩ = 0.45 W, and 0.25 A² × 4 × 50 mΩ = 0.05 W: together 0.50 W.
5. The alternating field of the neighbouring conductors induces eddy currents in the wire, and these grow quickly with its thickness. Beyond about one skin depth the added copper carries little of the wanted current and a lot of eddy current.

</details>

## Where AIPE uses this

[AIPE Magnetics Design](https://github.com/AIPE-Labs/AIPE-Magnetics-Design/blob/v0.8.0/docs/models.md) holds the Steinmetz model, the improved generalised Steinmetz equation and Dowell's winding loss, and applies them to the materials of the AIPE Magnetics Database with the range each fit is valid in. Release v0.8.0 was installed and run for this lesson. Given the assumed exponents of this lesson, its closed form for a triangular flux returns the loss densities of the lab; the lab makes that comparison when the package is installed.

Its winding-loss model was read and not compared, and no catalogue material was used here. The tool states that it ignores the average flux density, as this lesson does, and it is not a thermal model.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- K. Venkatachalam, C. R. Sullivan, T. Abdallah and H. Tacca, "Accurate prediction of ferrite core loss with nonsinusoidal waveforms using only Steinmetz parameters", IEEE Workshop on Computers in Power Electronics, 2002.
- P. L. Dowell, "Effects of eddy currents in transformer windings", Proceedings of the IEE, vol. 113, 1966.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapters on basic magnetics theory and on transformer design.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Inductor design step by step](inductor-design-step-by-step.md). Next: [The transformer in a converter: model and design](../isolated-and-resonant/transformer-design-for-converters.md).
