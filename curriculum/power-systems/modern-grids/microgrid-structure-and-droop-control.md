# Microgrids: islanding, sharing and coming back

> Module: `ps.microgrids` · Microgrids, lesson 1 of 1 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_microgrid.py`

When the grid is lost, a network with its own sources can carry on alone. This lesson islands the course network, shares its load between two sources and brings it back.

## What you will be able to do

- Describe AC, DC and hybrid microgrids and the roles in them: forming the grid, feeding it, storing, consuming
- Compute how a generator set and a converter share active power by frequency droop, and say why sharing reactive power is poor in a resistive low-voltage network
- Walk through islanding and through coming back, and say what secondary control restores

## The key picture

![A single-line diagram from top to bottom: the grid and bus 1 above a breaker marked open, the transformer below it, then bus 2 with the generator set, cable A to bus 3 with the load, and cable B to bus 4 with the converter; the power of each source is written beside it](../../../assets/power-systems/modern-grids/ps20-island.svg)

*Figure 1. The course network as an island: what each source gives, from the power flow of the island.*

The breaker at bus 1 is open and the grid is gone. The generator set at bus 2 and the converter at bus 4 feed the load at bus 3, 40 kW at a power factor of 0.9. All parameters are representative and assumed, and every result is a model result, not a measurement.

Such a network is a microgrid: sources, storage and loads behind one point of connection, able to run with the grid or as an island.

## Three kinds and four roles

![A single-line diagram of a hybrid microgrid: the grid feeds an AC busbar through one breaker; on the AC busbar hang a generator set marked as forming and a load marked as consuming; a converter joins it to a DC busbar with a solar generator marked as feeding, a battery marked as storing and a second load](../../../assets/power-systems/modern-grids/ps20-kinds.svg)

*Figure 2. A hybrid microgrid: an AC busbar and a DC busbar joined by a converter, with the four roles.*

An AC microgrid has an AC busbar only, like the island of Figure 1. A DC microgrid has a DC busbar, where sources share by voltage droop ([DC networks](hvdc-and-dc-distribution.md)). A hybrid one joins the two by a converter.

Something must form the grid: hold voltage and frequency as a voltage source. A generator set does, and so does a converter with the control of [Grid-forming converters: droop and virtual inertia](grid-forming-converters.md). Other sources feed: [the grid-following converter](grid-following-converter-and-pll.md) injects current into a voltage that others hold.

Storage takes or gives power; loads consume. In the model of Figure 1 the generator set forms the island; the converter shares active power by its droop, where a grid-forming converter would also hold a voltage.

## Sharing by frequency droop

![Two straight lines of frequency against power falling from 50 hertz at no load, a shallow one for the generator set and a steeper one for the converter, and a dashed level line that cuts both; the two points where it cuts them are marked](../../../assets/power-systems/modern-grids/ps20-droop.svg)

*Figure 3. The droop lines of the two sources and the frequency at which they meet. The converter's droop is varied from 1 % to 8 %; the design has 4 %. At 8 % it gives 3.94 kW and the island runs at 48.43 Hz. The lines give nothing at 50 Hz, no load at nominal frequency: a different case from the "generator on" case of the power-flow lessons, where the set delivers 30 kW on the grid, and from the grid-forming lesson, which put 50 Hz at the island's load before the step. On the AIPE website the droop of the converter can be changed.*

[Frequency control](../dynamics-and-stability/frequency-control-and-droop.md) gave a unit with droop its gain. Source $$i$$ has the rated power $$P_{r,i}$$, in W, and the droop $$R_i$$, in per unit. Here its line gives nothing at the nominal frequency $$f_0$$, 50 Hz, so at the frequency $$f$$, in Hz, it gives

$$
P_i = K_i\,(f_0 - f), \qquad K_i = \frac{P_{r,i}}{R_i\,f_0}
$$

An island has one frequency, and the powers add up to the load $$P_L$$, in W:

$$
f = f_0 - \frac{P_L}{K_1 + K_2}, \qquad P_i = P_L\,\frac{K_i}{K_1 + K_2}
$$

Equal droops share as the ratings are, here 48 to 10.

In [Newton-Raphson power flow](../network-analysis/newton-raphson-power-flow.md) the slack bus supplied the cable losses at 50 Hz; an island has none, and its frequency is the unknown that balances it.

The lab solves the frequency with the voltages of buses 3 and 4, per unit on 100 kVA, the load a constant active and reactive power. The generator set holds bus 2 at 1.000 pu and gives all the reactive power; the converter runs at unity power factor.

At 1 % droop the law asks 19.02 kW of the converter, more than its rating: the lab does not cap it, and a real converter would be at its limit.

## Why reactive power shares poorly here

![Two straight lines from the origin: the voltage rise at bus 4 for active power, which is steep, and for the same reactive power, which is a quarter as steep; both are marked at the power the converter injects](../../../assets/power-systems/modern-grids/ps20-terms.svg)

*Figure 4. The voltage rise along cable B for active power and, as a what-if, for the same reactive power.*

[Lines and cables](../ac-power-networks/lines-and-cables.md) gave the voltage difference along a cable, from its resistance $$r$$ and reactance $$x$$ and the active power $$p$$ and reactive power $$q$$ it carries, all in per unit:

$$
\lvert V_4 \rvert - \lvert V_2 \rvert \approx r\,p + x\,q
$$

Where lines are inductive, voltage follows $$q$$, and a droop of voltage against reactive power shares it as frequency droop shares active power. This cable has four times as much resistance as reactance: the converter's 7.19 kW raise bus 4 by 0.29 %, the same number of kvar by 0.07 %.

A droop of the terminal voltage here would mostly see the active flows; a converter that droops the voltage behind its own filter inductor has an inductive path of its own, which is why such designs add one. Voltage differs from bus to bus, so the cable in front of each source shifts its share. The design holds no voltage droop and the lab models none.

## Islanding and coming back

![A line of frequency through five numbered stages: level at 50 hertz, a fall where the breaker opens, a lower level, a rise back to 50 hertz, and the breaker closing at 50 hertz](../../../assets/power-systems/modern-grids/ps20-sequence.svg)

*Figure 5. The frequency of bus 2 through islanding, restoring and reconnecting; the levels are computed, the time has no scale.*

The loss of the grid must be detected and the breaker opened. The forming sources hold voltage and frequency, and load is shed if generation is short.

Here it is not: the sources have 58 kW of rated power. With the generator set off, the converter's 10 kW could not carry 40 kW: at least 30 kW would be shed. Protection changes: a fault fed by converters can stay below the pick-up currents of [Overcurrent protection](../network-analysis/overcurrent-protection-and-coordination.md).

Secondary control is slower: it shifts both droop lines up until the frequency is nominal, and restores the voltage by its set-point. The design holds no gain for it: it is drawn, not simulated.

Before the breaker closes, the two sides must agree in voltage magnitude, frequency and phase angle. At the frequency of stage 2 the angle across the open breaker would turn once every 0.70 s.

## Worked example

The island of Figure 1; every value is assumed.

1. The generator set has 48 kW rated, the converter 10 kW, both a droop of 4 %; the load is 40 kW.
2. Gains: 4 % of 50 Hz is 2 Hz, and 48 kW and 10 kW over 2 Hz give 29 kW/Hz together.
3. The load alone, 40 kW over 29 kW/Hz: 48.62 Hz; the set gives 33.1 kW, the converter 6.9 kW.
4. With the cable losses of 1.73 kW, from the power flow of the island: 48.56 Hz, 34.53 kW and 7.19 kW.
5. Voltages: bus 3 at 0.963 pu, bus 4 at 1.003 pu, inside the assumed band of 5 %.
6. Secondary control: both lines raised by 1.44 Hz give 50 Hz with the same powers.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_microgrid.py
python labs/power-systems/ps_microgrid.py --converter-droop 0.02 --no-sweep
python labs/power-systems/ps_microgrid.py --load-power 50e3 --no-sweep
```

The script needs only Python.

Predict first: the second command halves the converter's droop. Does the island's frequency rise or fall, and which source gains?

## Check yourself

1. The converter's droop is 2 % instead of 4 %. Share the 40 kW of the load alone, without losses, and find the frequency. What does the converter's rating say to the result?
2. The load is 50 kW instead of 40 kW, both droops 4 %. Share the load alone and find the frequency. Is the generator set within its rating?
3. The converter is at its limit of 10 kW. Without losses, what does the generator set give for the load of 40 kW, and at what frequency does the island run?
4. Secondary control shifts both droop lines by the same amount. Why does the sharing stay as it was, and what shift does the load alone, without losses, need?
5. Cable A is 0.08 + j0.02 pu on the design's base of 100 kVA and carries the load's 0.4 pu of active and 0.194 pu of reactive power. Compute the two terms of the rule and compare their sum with the power flow.

<details><summary>Answers</summary>

1. The converter now has 10 kW over 1 Hz, 10 kW/Hz, and the gains add to 34 kW/Hz. The set gives 28.24 kW and the converter 11.76 kW, at 48.82 Hz. That is more than the converter's 10 kW: it would be at its limit.
2. 50 kW over 29 kW/Hz is a fall of 1.72 Hz, to 48.28 Hz. The set gives 41.38 kW, within its 48 kW, and the converter 8.62 kW.
3. The set gives the remaining 30 kW alone. With its 24 kW/Hz that is a fall of 1.25 Hz, to 48.75 Hz; with the losses the lab finds 31.74 kW and 48.68 Hz.
4. A shift moves both lines up and leaves both gains as they were, so at any frequency the ratio of the powers is unchanged. The load alone needs 40 kW over 29 kW/Hz, 1.38 Hz; with the losses it is 1.44 Hz.
5. $$r\,p$$ = 3.20 % and $$x\,q$$ = 0.39 %, together 3.59 %; the power flow of the island gives a fall of 3.73 %. The active power makes nearly all of it.

</details>

## Where AIPE uses this

No AIPE tool computes a microgrid yet. `labs/power-systems/network_design.py` holds the design.

## Sources

This lesson was developed from the lessons it builds on; no external source is reproduced or needed to follow it.

Previous: [DC networks: from the DC link to HVDC](hvdc-and-dc-distribution.md).
