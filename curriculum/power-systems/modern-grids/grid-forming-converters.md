# Grid-forming converters: droop and virtual inertia

> Module: `ps.grid-converters` · Grid-connected converters, lesson 4 of 4 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_grid_forming.py`

A grid-following converter needs a voltage to follow. This lesson gives the same converter a control that makes the voltage itself, and computes the frequency of its island after a load step.

## What you will be able to do

- Contrast a converter that behaves as a voltage source with one that behaves as a current source, at a load step and at a fault
- Derive the droop of frequency against power from the power-angle relation
- Add virtual inertia, compute the first rate of change of frequency and the lowest point after a step, and state what the converter does when its current limit is reached

## The key picture

![Two small circuits side by side: on the left an alternating voltage source feeds a load resistance through an inductor; on the right a current source feeds two open terminals whose voltage other sources hold](../../../assets/power-systems/modern-grids/ps17-sources.svg)

*Figure 1. The same converter as a voltage source behind its reactance and as a current source.*

[The grid-following converter and its PLL](grid-following-converter-and-pll.md) made the inverter of the course a current source. With another control the same bridge holds a voltage $$E$$, in V (RMS, line-to-line), at an angle $$\theta$$, in rad, that it chooses itself. Between that voltage and the terminals lies the reactance $$x$$ of its inductor: 2.5 mH in the inverter lessons, 0.785 Ω at 50 Hz.

Such a converter forms a grid and can feed an island alone. All parameters are representative and assumed, and every result is a model result, not a measurement.

## A load step and a fault

![A plot of terminal voltage against current: the voltage source is a nearly level line that turns straight down at its current limit, the current source is an upright line, and two rays from the origin are the load before and after the step](../../../assets/power-systems/modern-grids/ps17-characteristic.svg)

*Figure 2. Terminal voltage against current for the two kinds of source, with the load before and after the step. The angle of $$E$$ against the terminals moves from 1.41° to 2.25°.*

The converter carries 5 kW alone and the load, taken as a resistance, steps up by 3 kW. The voltage source holds $$E$$ at nominal and the terminal voltage follows, 0.999 pu after the step, so the load draws its new current at once: 11.5 A instead of 7.2 A (RMS).

A current source keeps its 7.2 A. Into the larger load that leaves 0.625 pu of the voltage, unless another source holds it.

At a short circuit at the terminals the voltage source would give its phase voltage over $$x$$, $$E/(\sqrt{3}\,x)$$: 294 A, 18.3 times its rated current.

It limits the current, at the assumed 1.2 pu of [Grid codes, reactive support and fault ride-through](grid-codes-and-fault-ride-through.md), 19.2 A. While it limits, it is no longer a voltage source: what happens then depends on its control and is not computed here.

## Droop from the power-angle relation

![A block diagram: the power set-point enters a summing junction, a block for the droop and a block for the virtual inertia give the frequency deviation, and an integrator gives the angle; on the way back the voltage source with that angle and the measurement of its power return to the junction](../../../assets/power-systems/modern-grids/ps17-control.svg)

*Figure 3. Grid-forming control: measured power sets the frequency, and the frequency is integrated to the angle of the voltage source.*

[The synchronous generator in the network](../machines-and-transformers/synchronous-generator-in-the-network.md) gave the power $$P$$, in W, of a voltage behind a reactance. Let it face a voltage $$V$$, in V (line-to-line, so that $$P$$ is the three-phase power), and lead it by a small angle $$\delta$$, in rad:

$$
P = \frac{E V}{x}\sin\delta \approx \frac{E V}{x}\,\delta
$$

Power follows the angle, and the angle integrates a frequency difference, with $$f$$ the frequency of the source and $$f_g$$ that of the voltage it faces, in Hz:

$$
\frac{d\delta}{dt} = 2\pi\,(f - f_g)
$$

A source that runs fast gains angle and delivers more. Let its frequency fall in proportion to its power, from the nominal $$f_0$$ at the set-point $$P_{set}$$:

$$
f = f_0 - \frac{P - P_{set}}{K}
$$

$$
K = \frac{P_r}{R\,f_0}
$$

A source that delivers too much then slows down, loses angle and delivers less. The loop comes to rest where all sources have one frequency: each carries its set-point plus $$K$$, in W/Hz, times the fall, so they share a change of load in proportion to their gains. $$K$$ holds the droop $$R$$ and the rated power $$P_r$$ of [Frequency control](../dynamics-and-stability/frequency-control-and-droop.md), and the loop needs no PLL.

The relation needs an inductive path between the source and its terminals, here the converter's own filter inductor of 2.5 mH. The droop law is the designer's choice; the relation shows why sources that follow it settle at one frequency.

## Virtual inertia

![The frequency after the load step for one virtual inertia constant: from 50 hertz it falls along a curve that flattens onto a dashed line at the steady value, with a straight first slope drawn from the moment of the step](../../../assets/power-systems/modern-grids/ps17-inertia.svg)

*Figure 4. The frequency of the island after the load step. With 0.5 s the frequency starts at −13.50 Hz/s and $$\tau$$ is 44 ms; with 5 s, at −1.35 Hz/s and 444 ms. On the AIPE website the virtual inertia constant can be changed.*

Droop alone makes the frequency jump with the load. The control can give it the equation of a rotor instead, with an inertia constant $$H$$, in s, on the rating $$S_r$$, in VA:

$$
\frac{2 H S_r}{f_0}\,\frac{df}{dt}
$$

$$
{} = P_{set} - K\,(f - f_0) - P
$$

Alone on the island, $$P$$ is the load, and $$P_{set}$$ is the 5 kW it carries before the step: the frequency is 50 Hz there, as in the frequency lesson. After a step $$\Delta P$$, in W, the frequency starts to fall at $$-\Delta P\,f_0/(2 H S_r)$$, with the time constant $$\tau$$, in s:

$$
\tau = \frac{2 H S_r}{f_0 K}
$$

$$
f(t) = f_0 - \frac{\Delta P}{K}\left(1 - e^{-t/\tau}\right)
$$

The fall is of first order, so the lowest point is the settled value. $$H$$ is varied here from 0 to 5 s; the design has 2 s.

Alone, the converter supplies the step at once whatever $$H$$ is: the inertia shapes only its frequency.

## Against the generator set

![Two curves of frequency deviation against time, in multiples of the steady deviation: the converter falls smoothly to minus one and stays; the generator set falls to about minus two and a half, swings back and settles at minus one](../../../assets/power-systems/modern-grids/ps17-against-set.svg)

*Figure 5. The fall of the frequency for the converter and for the generator set, each in multiples of its own steady deviation. After its step of 10 kW the generator set of the frequency lesson was lowest at 48.97 Hz after 0.41 s and settled at 49.58 Hz.*

The lowest point of the generator set lay 2.48 times as deep as its settled value, because its governor answers with a lag of 0.5 s.

The design holds no lag for the converter's droop, so its frequency never passes below the settled value. The model holds only inside the rated current.

## Worked example

The inverter of the course alone on an island; every value is assumed.

1. The converter: 11.11 kVA, 10 kW rated, a droop of 4 %, a virtual inertia constant of 2 s, at 50 Hz. It carries 5 kW, its set-point, and the load steps up by 3 kW.
2. Droop gain: 4 % of 50 Hz is 2 Hz, and 10 kW over 2 Hz is 5 kW/Hz.
3. Steady deviation, 3 kW over 5 kW/Hz: −0.60 Hz. The frequency settles at 49.40 Hz.
4. First rate, from 3 kW × 50 Hz over 2 × 2 s × 11.11 kVA: −3.38 Hz/s.
5. Time constant, 2 × 2 s × 11.11 kVA over 50 Hz × 5 kW/Hz: 178 ms. The lowest point is the settled 49.40 Hz.
6. Current after the step, 8 kW at nominal voltage and unity power factor: 11.5 A (RMS), inside the rated 16.04 A.
7. A short circuit at the terminals: behind 0.785 Ω the source would give 294 A; the assumed limit of 1.2 pu allows 19.2 A.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_grid_forming.py
python labs/power-systems/ps_grid_forming.py --inertia-constant 0 --no-sweep
python labs/power-systems/ps_grid_forming.py --droop 0.02 --no-sweep
```

The script needs only Python.

Predict first: the third command sets the droop to 2 %. Which numbers of the worked example change?

## Check yourself

1. The load step is 4 kW instead of 3 kW. Find the steady deviation and the first rate of change of frequency.
2. The virtual inertia constant is 4 s instead of 2 s. Which numbers of the worked example change, and to what?
3. A current source feeds the load of 5 kW, a resistance, and nothing else holds the voltage. The load steps to 8 kW. What voltage and what power does the load get?
4. Suppose the inductor of the converter had 5 mH instead of 2.5 mH. What would the voltage source give into a short circuit at its terminals, and what does the limit allow?
5. Why does the frequency of the generator set dip below its settled value while that of the converter does not?

<details><summary>Answers</summary>

1. 4 kW over 5 kW/Hz gives −0.80 Hz, and $$-4 \times 50/(2 \times 2 \times 11.11)$$ = −4.50 Hz/s.
2. The first rate becomes −1.69 Hz/s and the time constant 356 ms. The settled 49.40 Hz stays.
3. The current stays and the resistance has fallen to five eighths: 0.625 pu and 3.125 kW.
4. The reactance doubles to 1.571 Ω, so the source would give 147 A. The limit stays 19.2 A: it belongs to the switches.
5. The governor answers after a lag; until then the rotor keeps slowing. The converter's droop has no lag.

</details>

## Where AIPE uses this

No AIPE tool designs grid-forming control yet. `labs/power-systems/network_design.py` holds the design.

## Sources

This lesson was developed from the lessons it builds on; no external source is reproduced or needed to follow it.

Previous: [Weak grids and the short-circuit ratio](weak-grids-and-short-circuit-ratio.md). Next: [Converter-dominated grids: less inertia, less fault current](low-inertia-systems.md).
