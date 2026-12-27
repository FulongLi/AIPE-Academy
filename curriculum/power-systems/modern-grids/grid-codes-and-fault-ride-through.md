# Grid codes, reactive support and fault ride-through

> Module: `ps.grid-converters` · Grid-connected converters, lesson 2 of 4 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_ride_through.py`

A network operator lets a plant connect on conditions, written down in a grid code. This lesson names the kinds of condition and computes what the converter of the course network does in a voltage dip and for the voltage of its bus.

## What you will be able to do

- State the kinds of requirement a grid code makes and why each is made, without the numbers of any one code.
- Compute the voltage dip at the converter for a fault elsewhere in the network, and the reactive current the converter can add within its limit.
- Apply a characteristic of reactive power against voltage in a strong and in a weak connection, and explain riding through a fault.

## The key picture

![A single-line diagram from top to bottom: the grid, bus 1, the transformer and bus 2; cable A leads to bus 3, where a fault takes the voltage to zero; cable B leads to bus 4, where the converter stays connected at about three quarters of the nominal voltage.](../../../assets/power-systems/modern-grids/ps15-network.svg)

*Figure 1. The course network during a three-phase fault at bus 3: the converter at bus 4 sees a dip and stays connected.*

A fault at bus 3 takes the voltage there to zero. Bus 2 and bus 4 keep a part of theirs, as [Three-phase faults and the short-circuit level](../network-analysis/symmetrical-fault-currents.md) found: a voltage dip, which ends when the feeder's relay clears the fault.

All parameters are representative and assumed, the converter's characteristics included: no grid code's number is used, and every result is a model result, not a measurement.

## What a grid code asks, and why

![Three horizontal bars over a voltage axis: a long one for the voltage dip, in which the converter stays connected and gives reactive current; a short one round nominal voltage for the band of normal operation; and a shorter one inside it for the dead band of the reactive power.](../../../assets/power-systems/modern-grids/ps15-ranges.svg)

*Figure 2. The voltage axis of this design's converter: the dip, the band of normal operation and the dead band of its reactive power, all three assumed.*

A grid code makes four kinds of requirement:

- **Ranges of voltage and frequency** in which a plant must stay connected: a plant that leaves in a disturbance makes it worse.
- **Reactive capability**: reactive power to supply and absorb, often against voltage, because voltage is held locally.
- **Behaviour in a voltage dip**: stay connected while the voltage is above the code's curve of voltage against time, and feed reactive current meanwhile: fault ride-through.
- **Power quality**: limits on harmonics, flicker and unbalance, because all customers share one voltage.

Codes differ in every number; this lesson computes with the design's own assumed values (Figure 2). The design holds no times, so no curve against time is drawn.

## The dip at the converter

![A circuit: a source of 1 per unit behind the impedance of grid and transformer feeds bus 2; from there cable A leads to the fault at bus 3 and cable B to bus 4, where the converter stands as a current source.](../../../assets/power-systems/modern-grids/ps15-divider.svg)

*Figure 3. The fault at bus 3 as a circuit: the grid behind its impedance, the two cables, and the converter as a current source.*

With the grid alone, bus 2 is the tap of a voltage divider. No current flows in cable B, so bus 4 has the same voltage $$v$$, in pu of nominal:

$$
v = \frac{\lvert z_A \rvert}{\lvert z_s + z_A \rvert}
$$

$$z_s$$ is the impedance of grid and transformer and $$z_A$$ that of cable A, in pu on the common base $$S_b$$. The converter's current returns through $$z_4 = r_4 + jx_4$$: cable B, then $$z_s$$ and $$z_A$$ in parallel. Its active current $$i_a$$ and reactive current $$i_r$$, in pu of the rated current of its rating $$S_r$$, raise bus 4 by about

$$
\Delta v \approx \left(r_4\,i_a + x_4\,i_r\right)\frac{S_r}{S_b}
$$

## Reactive current first, inside the limit

![Two plots. Left, a quarter circle, the current limit, in the plane of active and reactive current, with an arrow from the origin to the present current. Right, both currents against the voltage that remains: the reactive current rises as the voltage falls, and the active current gives way once the limit is reached.](../../../assets/power-systems/modern-grids/ps15-dip.svg)

*Figure 4. Active and reactive current of the converter under the assumed dip characteristic, shown for 0.7 pu of remaining voltage. On the AIPE website the voltage that remains can be changed.*

[The grid-following converter and its PLL](grid-following-converter-and-pll.md) kept the current inside the circle of the rated current, 1 pu: the limit in normal operation. Only below the dip threshold the limit $$i_{max}$$ is an assumed 1.2 pu. $$i_r$$, in pu the $$-i_q$$ of that lesson, is positive when the converter supplies reactive power.

Below an assumed threshold of 0.9 pu the characteristic asks for reactive current in proportion to the missing voltage. The active current takes what the limit leaves, and never more than its value $$i_{a0}$$ before the fault:

$$
i_r = \min\left(i_{max},\; 2\,(1 - v)\right)
$$

$$
i_a = \min\left(i_{a0},\; \sqrt{i_{max}^2 - i_r^2}\right)
$$

Reactive current comes first by a rule from mostly inductive networks, where it is what raises the voltage; in this resistive low-voltage network the active current lifts more: the first term of $$\Delta v$$ is the larger. Riding through a fault is then four things: stay connected, limit the current, support the voltage, and return to the power from before once the fault is cleared.

## Reactive power against voltage: strong and weak

![A plot of the share of reactive power against voltage: the characteristic is flat at zero in a dead band round nominal voltage and slopes to plus one and minus one beside it. A dashed curve, the limit of the rated current, rises with the voltage. Two lines cross it: an almost upright one for the strong connection, which stops at the dashed curve, and a leaning one for the weak connection.](../../../assets/power-systems/modern-grids/ps15-volt-var.svg)

*Figure 5. The assumed characteristic of reactive power against voltage, the limit of the rated current, and the lines of a strong and a weak connection whose bus would stand at 0.95 pu without reactive power.*

In normal operation the assumed characteristic gives no reactive power within 2 % of nominal voltage and all it has at a deviation of 5 %, on a straight line between. Reactive power $$q$$ through a reactance $$x$$, both in pu on one base, moves the voltage by about

$$
\Delta v \approx x\,q
$$

The rule holds for a small change at nominal voltage; for bus 4 the power flow gives 0.24 % where the rule gives 0.26 %. Bus 4 is a strong connection, with a short-circuit ratio of 123; the design's weak connection is a pure reactance, on the converter's rating one over the short-circuit ratio.

Beside the active power $$P$$ the rated current leaves $$\sqrt{(vS_r)^2 - P^2}$$ at the voltage $$v$$: 4.84 kvar at nominal voltage, less below it. Characteristic and network settle where their lines cross (Figure 5), here from the low edge of the assumed band. The strong bus settles at 0.9518 pu, where the rated current leaves 3.44 kvar, a share of 0.71; the weak one, at a ratio of 5, at 0.9723 pu with a share of 0.26.

## Worked example

The fault at bus 3, then normal operation. Voltages in pu of nominal; currents RMS, in pu of rated current. Before the fault: nominal voltage, load neglected, generator set off.

1. Grid alone: the divider leaves 0.748 pu at bus 2 and bus 4.
2. Below 0.9 pu the assumed characteristic, read at that voltage, asks for $$2 \times (1 - 0.748)$$ = 0.504 pu of reactive current: 8.1 A.
3. The assumed limit of 1.2 pu leaves room for the whole active current from before the fault, 0.9 pu: 14.4 A.
4. With both currents bus 4 stands at 0.756 pu; reading that voltage, the converter settles there with a little less reactive current, 0.489 pu, still connected.
5. Normal operation: beside its active power the rating leaves 4.84 kvar at nominal voltage, which is 0.436 pu on the rating and 0.0484 pu on the common base.
6. Strong connection, first order: the reactance behind bus 4, 0.0537 pu, times 0.0484 pu moves the voltage by 0.26 %.
7. Weak connection, ratio 5: 0.2 pu times 0.436 pu moves it by 8.7 %.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_ride_through.py
python labs/power-systems/ps_ride_through.py --place 200
python labs/power-systems/ps_ride_through.py --active-power 0
```

The script needs only Python.

Predict first: the second command moves the fault to the middle of cable A, a variation. Does the converter keep its whole active current?

## Check yourself

1. Name the four kinds of requirement a grid code makes, and say for each why it is made.
2. The voltage at the converter falls to 0.6 pu. Find its reactive and its active current under the assumed characteristic, in pu and in A (rated current 16.04 A).
3. In the worked example the converter's current returns through $$z_4$$ = 0.0588 + j0.0378 pu on the common base of 100 kVA; its rating is 11.11 kVA. By how much does it raise bus 4, and which current does most of it?
4. With no active power (third command) the whole rating is reactive power. By the first-order rule, how far does it move bus 4, and the weak connection at a ratio of 5? Is the rule still good there?
5. A bus would stand at 0.95 pu without reactive power. Where does the assumed characteristic settle on the weak connection at a ratio of 5?

<details><summary>Answers</summary>

1. Ranges of voltage and frequency in which to stay connected: plants that leave in a disturbance make it worse. Reactive capability: voltage is held locally, by reactive power. Behaviour in a dip: generation must not be lost through a fault that the protection clears, and reactive current supports the voltage meanwhile. Power quality: all customers share one voltage.
2. $$i_r = 2 \times (1 - 0.6)$$ = 0.80 pu, 12.8 A. The limit leaves $$\sqrt{1.2^2 - 0.8^2}$$ = 0.894 pu, 14.3 A, a little less than the 0.9 pu from before the fault: the current is at its limit.
3. $$(0.0588 \times 0.9$$ $${} + 0.0378 \times 0.504)$$ $${} \times 11.11/100$$ = 0.0080 pu, from 0.748 pu to 0.756 pu. The active current does most of it, through the resistance of the cables: 0.053 against 0.019 in the bracket.
4. Bus 4: $$0.0537 \times 0.1111$$ = 0.60 %. Weak connection: $$0.2 \times 1$$ = 20.0 %. A fifth of the voltage is no small change: behind a source of 1 pu the exact value there is 17.1 %.
5. On the line of the network $$v = 0.95 + 0.0872 \times s$$, and on the characteristic the share is $$s = (0.98 - v)/0.03$$. Together: $$v$$ = 0.9723 pu and $$s$$ = 0.26. A quarter of the reactive power lifts the bus by 2.2 %, and the rated current allows it.

</details>

## Where AIPE uses this

No AIPE tool checks a converter against a grid code or computes its ride-through yet. The design is held in `labs/power-systems/network_design.py`.

## Sources

This lesson was developed from the lessons it builds on; no external source is reproduced or needed to follow it. A grid code is a published document of a network operator; none is quoted here, and the one that applies to a plant must be read in its current edition.

Previous: [The grid-following converter and its PLL](grid-following-converter-and-pll.md). Next: [Weak grids and the short-circuit ratio](weak-grids-and-short-circuit-ratio.md).
