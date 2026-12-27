# The power transformer: tests, losses and regulation

> Module: `md.transformers` · Transformer principles, lesson 1 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/machines-and-drives/md_transformer_tests.py`

A power transformer is judged by two things: how much power it loses, and how far its output voltage moves between no load and full load. This lesson finds its equivalent circuit from two simple tests and reads both answers from that circuit.

## What you will be able to do

- Refer the equivalent circuit of a transformer to one winding, state it in per cent of the rating, and obtain its parameters from the open-circuit test and the short-circuit test.
- Compute the efficiency against the load and find the load of best efficiency.
- Compute the voltage regulation at a power factor.

## The key picture

![A circuit: the terminals of the high-voltage winding lead to an ideal transformer; behind it a resistor and an inductor lie in series, then a resistor and an inductor lie side by side across the line, before the terminals of the low-voltage winding](../../../assets/machines-and-drives/machine-fundamentals/md03-circuit.svg)

*Figure 1. The equivalent circuit of T1, one phase, referred to the 400 V winding.*

The transformer is T1 of the course network: 100 kVA, 11 kV / 400 V, three-phase, of which the circuit shows one phase of the star equivalent. Voltages are quoted line to line and powers for three phases, so a phase sees 400 V / $$\sqrt{3}$$ = 231 V. All its parameters are representative and assumed; they describe no product.

[The transformer in a converter](../../power-electronics/isolated-and-resonant/transformer-design-for-converters.md) introduced the ideal transformer with a magnetising and a leakage inductance. A power transformer adds two resistances: $$R$$ for the copper of the windings and $$R_c$$ for the loss in the core.

Referring moves every element to one side of the ideal transformer; an impedance changes by the square of the voltage ratio on the way. Divide each impedance by the base impedance of its own side, $$Z_\text{base} = V_r^2/S$$ with the rated voltage $$V_r$$ and the rated apparent power $$S$$, and the result is the same on both sides. So T1 has $$R$$ = 1.0 % and $$X$$ = 3.87 % on either winding.

## The open-circuit test finds the core

![A circuit: an AC source feeds the low-voltage terminals; the core-loss resistance and the magnetising reactance lie across it and carry the current; the series resistance and reactance lead to two open terminals and are drawn dashed](../../../assets/machines-and-drives/machine-fundamentals/md03-open.svg)

*Figure 2. Open-circuit test of T1, made on the 400 V winding.*

Apply the rated voltage to one winding and leave the other open. The only current is what the core needs, 1.5 % of the rated current, so $$R$$ and $$X$$ carry next to nothing and the wattmeter reads the core loss alone. From the rated line-to-line voltage $$V_r$$, the current $$I_0$$ and the power $$P_0$$:

$$
R_c = \frac{V_r^2}{P_0}
$$

$$
\lvert Y_0 \rvert = \frac{\sqrt{3}\,I_0}{V_r}
$$

$$
X_m = \frac{1}{\sqrt{\lvert Y_0 \rvert^2 - 1/R_c^2}}
$$

It is made on the low-voltage winding, where the rated voltage is easier to supply.

## The short-circuit test finds the windings

![A circuit: an AC source feeds the high-voltage terminals through the series resistance and reactance; a wire shorts the low-voltage terminals; the core-loss resistance and the magnetising reactance lie across that wire and are drawn dashed](../../../assets/machines-and-drives/machine-fundamentals/md03-short.svg)

*Figure 3. Short-circuit test of T1, fed from the 11 kV winding.*

Short one winding and raise the voltage on the other until the rated current $$I_r$$ flows. The voltage $$V_k$$ this takes is only 4 % of the rated voltage, so the core is hardly magnetised and the wattmeter reads the loss in the windings alone: the load loss $$P_k$$.

$$
R = \frac{P_k}{3\,I_r^2}, \qquad \lvert Z \rvert = \frac{V_k}{\sqrt{3}\,I_r}, \qquad X = \sqrt{\lvert Z \rvert^2 - R^2}
$$

In ohms the test gives $$R$$ = 12.1 Ω on the 11 kV winding. Divided by the square of the turns ratio, 27.5, that is 16.0 mΩ on the 400 V winding; both are 1.0 % of the base impedance of their side.

In per cent the test reads the circuit directly: $$V_k/V_r$$ is $$\lvert Z \rvert$$, and $$P_k/S$$ is $$R$$.

## Efficiency: one loss is constant, one grows with the load

![Lines of text with the efficiency and the losses at this load, and two plots against the load: the efficiency rises steeply, peaks below half load and falls slowly; the no-load loss is a level line and the load loss a parabola that crosses it where the efficiency peaks](../../../assets/machines-and-drives/machine-fundamentals/md03-load.svg)

*Figure 4. Efficiency and the two losses of T1 against the load, at power factor 0.9. On the AIPE website the load can be changed.*

The core loss $$P_0$$ is there whenever the transformer is energised. The load loss grows with the square of the current. At the share $$x$$ of the rated apparent power and the power factor $$\cos\varphi$$, the efficiency is

$$
\eta = \frac{x\,S\cos\varphi}{x\,S\cos\varphi + P_0 + x^2 P_k}
$$

It is best where the two losses are equal, at $$x = \sqrt{P_0/P_k}$$. For T1 that is 45 % of the rating, where the efficiency reaches 99.0 %.

## Regulation: the drop along the voltage

![A phasor diagram of the voltage drop alone: the drop in the resistance points along the current, the drop in the reactance stands on its tip at right angles, and their sum is split into a part along the reference axis and a part across it](../../../assets/machines-and-drives/machine-fundamentals/md03-phasors.svg)

*Figure 5. The voltage drop of T1 at full load and power factor 0.9 lagging.*

Regulation is the rise of the secondary voltage when the load is taken off, as a share of the rated voltage, with the primary voltage held. Take the secondary voltage at its rated value as the reference phasor ([Phasors, impedance and AC power](../../foundations/circuits/phasors-impedance-and-ac-power.md)) and the current phasor $$I$$ in per unit, of magnitude $$x$$ and lagging it by $$\varphi$$. With $$R$$ and $$X$$ in per unit, the regulation $$\varepsilon$$ is

$$
\varepsilon = \lvert 1 + (R + jX)\,I \rvert - 1
$$

$$
{} \approx x\,(R\cos\varphi + X\sin\varphi)
$$

The approximation keeps the part of the drop that lies along the secondary voltage. The part across it, 3.05 % here, turns the primary voltage and hardly lengthens it. Exactly, T1 has 2.63 %; the approximation gives 2.59 %.

## A leading load can raise the voltage

![A curve of the full-load regulation against the angle of the load, from a leading to a lagging current: negative for a strongly leading load, zero at a slightly leading one, positive at unity power factor and for every lagging load](../../../assets/machines-and-drives/machine-fundamentals/md03-power-factor.svg)

*Figure 6. Full-load regulation of T1 against the angle of the load.*

For a current that leads the voltage, $$\sin\varphi$$ is negative, and the drop in $$X$$ works against the drop in $$R$$. At unity power factor the regulation of T1 is 1.07 %. At power factor 0.96 leading it is zero, and at 0.9 leading it is −0.71 %: the secondary voltage is higher under load than without it.

## Worked example

T1 of the course network; every value is assumed.

1. Open circuit, on the 400 V winding at rated voltage: the meters read 1.5 % of the rated current and 200 W.
2. Short circuit, fed from the 11 kV winding at rated current: 440 V, which is 4 % of the rated voltage, and 1000 W.
3. Circuit: the load loss is 1 % of the rating, which is $$R$$, and $$X = \sqrt{\lvert Z \rvert^2 - R^2}$$ = 3.87 %.
4. Full load at power factor 0.9: 90 kW leave the transformer, the losses are 200 W + 1000 W = 1200 W, and the efficiency is 98.7 %.
5. Best efficiency: the load loss equals 200 W at 45 % of the rating, where the efficiency is 99.0 %.
6. Regulation at full load and power factor 0.9 lagging: 2.6 %, exactly and by the approximation.

A calculation on a linear circuit with assumed parameters, not a measurement: a real test also corrects the measured load loss for the temperature of the windings.

## Try it

```sh
python labs/machines-and-drives/md_transformer_tests.py
python labs/machines-and-drives/md_transformer_tests.py --load 0.5
python labs/machines-and-drives/md_transformer_tests.py --leading
```

The script needs only Python. The values of this lesson are in `circuit`, `open_circuit_test`, `short_circuit_test`, `recovered`, `operation` and `regulation`.

Predict first: at half load and the same power factor, which loss changes and by how much, and does the efficiency rise or fall?

## Check yourself

1. A 500 kVA transformer needs 5 % of its rated voltage to drive the rated current through a shorted winding, and the wattmeter reads 5000 W. What are $$R$$ and $$X$$ in per cent?
2. The open-circuit test of the same transformer reads 800 W. At which load is its efficiency best?
3. What is its efficiency at full load and power factor 0.8?
4. Estimate its regulation at full load for power factor 0.8 lagging and for power factor 0.8 leading.
5. Its low-voltage winding is rated 400 V and its high-voltage winding 10 kV. What is the magnitude of its series impedance in ohms on each side?

<details><summary>Answers</summary>

1. $$R$$ = 5000 W / 500 kVA = 1 %. $$\lvert Z \rvert$$ = 5 %, so $$X = \sqrt{5^2 - 1^2}$$ % = 4.90 %.
2. Where the load loss equals the no-load loss: $$x = \sqrt{800/5000}$$ = 0.4, which is 40 % of the rating.
3. Output 500 kVA × 0.8 = 400 kW; losses 800 W + 5000 W = 5.8 kW; $$\eta$$ = 400 kW / 405.8 kW = 98.57 %.
4. $$\sin\varphi$$ = 0.6. Lagging: 1 % × 0.8 + 4.90 % × 0.6 = 3.74 %. Leading: 1 % × 0.8 − 4.90 % × 0.6 = −2.14 %; the voltage rises under load.
5. Low-voltage side: $$Z_\text{base}$$ = (400 V)² / 500 kVA = 0.32 Ω, and 5 % of it is 16 mΩ. High-voltage side: $$Z_\text{base}$$ = (10 kV)² / 500 kVA = 200 Ω, and 5 % of it is 10 Ω.

</details>

## Where AIPE uses this

T1 is the transformer of the course network, and its circuit in per cent is the per-unit model of [Three-phase system fundamentals: balanced operation, power and the per-unit system](../../power-systems/ac-power-networks/three-phase-fundamentals.md). An induction machine is described by a circuit of the same kind, with a secondary resistance that depends on the speed. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. E. Fitzgerald, C. Kingsley and S. D. Umans, *Electric Machinery*, 6th edition, McGraw-Hill, 2003: the chapter on transformers.
- S. J. Chapman, *Electric Machinery Fundamentals*, 5th edition, McGraw-Hill, 2012: the chapter on transformers.

This lesson builds on [The transformer in a converter: model and design](../../power-electronics/isolated-and-resonant/transformer-design-for-converters.md) and [Phasors, impedance and AC power](../../foundations/circuits/phasors-impedance-and-ac-power.md). Previous: [Losses, efficiency and ratings: what a nameplate promises](losses-efficiency-and-ratings-of-machines.md). Next: [Windings and the rotating field](windings-mmf-and-the-rotating-field.md).
