# Transformers in the network: connections, vector groups and taps

> Module: `ps.transformers` · Transformers in power networks, lesson 1 of 1 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_transformer.py`

A three-phase transformer does more than change a voltage: its connection turns the phase and decides what a load on one phase does upstream, and its taps move every voltage behind it. This lesson places the transformer of the course network and sets its tap.

## What you will be able to do

- Predict the ratio and the phase shift of star and delta connections and read a vector group such as Dyn11.
- Place a transformer in the per-unit network as r + jx, read what voltage it costs at a load, and choose a tap that brings a busbar back into the voltage band.
- Say which connections let zero-sequence current pass and what an earthed star point does.

## The key picture

![A circuit with three transformer limbs one below the other: on the left the 11 kV windings are joined in a ring, the delta, with the lines A, B and C at its corners; on the right one end of each 400 V winding goes to a line a, b or c and the other ends meet in an earthed star point that is brought out as the neutral](../../../assets/power-systems/machines-and-transformers/ps03-windings.svg)

*Figure 1. The windings of T1: a delta on the 11 kV side, a star with an earthed star point on the 400 V side.*

A three-phase transformer has three limbs, and each limb carries one winding of each side; dots mark the winding ends that are positive together. The letters of a vector group say how the windings of a side are joined: D or d for a delta, Y or y for a star, n for a star point that is brought out.

T1 is a Dyn11 transformer. A delta winding lies between two lines and carries the line-to-line voltage, 11 kV. A star winding lies between a line and the star point and carries the phase voltage, 230.9 V.

The turns ratio is therefore 47.6 and not 27.5, the ratio of the line voltages: it is larger by $$\sqrt{3}$$. The transformer as a circuit is the subject of [The transformer in a converter: model and design](../../power-electronics/isolated-and-resonant/transformer-design-for-converters.md). All data of T1 are assumed.

## Why the low voltage is ahead

![A phasor diagram: the three phase voltages of the 11 kV side 120 degrees apart; the negative of B on the tip of A gives the line voltage from A to B, which points 30 degrees above A and is longer; the phase voltage a of the 400 V side lies along it](../../../assets/power-systems/machines-and-transformers/ps03-phase-shift.svg)

*Figure 2. The voltage of a delta winding is the difference of two phase voltages, and the star winding on the same limb follows it.*

Take the phase voltages $$V_A$$, $$V_B$$ and $$V_C$$ of the 11 kV side, each from line to neutral. The winding between the lines A and B carries their difference:

$$
V_{AB} = V_A - V_B = \sqrt{3}\,V_A\,\angle 30^{\circ}
$$

The winding of phase a sits on the same limb, so its voltage $$V_a$$ has the same direction. The low voltage is 30° ahead of the high voltage at every load.

The number of a vector group counts the shift in hours of a clock face, with the high voltage at twelve: eleven o'clock is 30° ahead. In a radial network the shift changes no magnitude and no power.

## What voltage the transformer costs

![Two stacked bars on one scale in per cent: the transformer costs a little over one per cent of the voltage, most of it through its reactance and the reactive power; cable A costs nearly four per cent, almost all of it through its resistance and the active power](../../../assets/power-systems/machines-and-transformers/ps03-cost.svg)

*Figure 3. The voltage that T1 and cable A cost in the base case, split into the part of the active and the part of the reactive power.*

In per unit T1 is the series impedance $$r + jx$$ of [the first lesson](../ac-power-networks/per-unit-network-and-single-line-diagram.md). An impedance that delivers the power $$p + jq$$ at the voltage $$v$$, all in per unit, costs about

$$
\Delta v \approx \frac{r\,p + x\,q}{v}
$$

as [Lines and cables](../ac-power-networks/lines-and-cables.md) showed for a cable. In the base case T1 delivers 31.8 kW to bus 2: the load's 40 kW and 1.8 kW of cable losses, less the 10 kW the converter injects at bus 4. It carries 37.9 % of its rated current and costs 1.10 % of the voltage, most of it through the reactive power.

Cable A is the opposite: it costs 3.77 %, almost all through the active power.

## A load on one phase

![The winding diagram again with one path on each side drawn in colour: on the 400 V side the current flows in line a, through the winding of the first limb and back in the neutral from the star point; on the 11 kV side it enters on line A, passes the winding of the same limb and leaves on line B](../../../assets/power-systems/machines-and-transformers/ps03-one-phase.svg)

*Figure 4. A load between line a and the neutral: the paths of its current on the two sides of T1.*

Many loads at 400 V lie between one line and the neutral. Their current returns in the neutral conductor to the star point, so the three line currents no longer add up to zero. They hold a zero-sequence part: a current that is equal in all three phases.

On every limb the ampere-turns of the two windings balance. A current in the winding of phase a therefore calls for a current in the delta winding of the same limb, which enters on line A and leaves on line B. As a thought experiment, put the 64.2 A per line of the 40 kW load at nominal voltage on phase a alone: lines A and B then carry 1.35 A and line C nothing.

The star point with its neutral gives the zero-sequence current a path, and the delta keeps it out of the 11 kV network. Earthing the star point gives the current of an earth fault a way back. A star-star transformer passes zero-sequence current only with both star points earthed; a star point connected to nothing offers no path.

## Choosing a tap

![Voltage of bus 2 and bus 3 against the five tap positions, with the band from 0.95 to 1.05 per unit shaded: both fall by about one step of voltage from each position to the next, bus 2 always above bus 3; at the nominal position bus 3 lies just inside the band](../../../assets/power-systems/machines-and-transformers/ps03-taps.svg)

*Figure 5. The voltages of bus 2 and bus 3 at each tap position, against the assumed band. On the AIPE website the tap position can be changed.*

T1 has five tap positions on its 11 kV winding, each 2.5 % of the turns from the next, and they are changed only with the transformer de-energised. Fewer turns on the 11 kV side give more volts per turn and so a higher low voltage.

The band of this network, 5 % either side of nominal, is an assumed planning value and no standard's number. With the load raised to 50 kW, bus 3 falls to 0.938 pu, and position −1 brings it back to 0.965 pu.

A tap moves all busbars together. It cannot close the gap between bus 2 and bus 3, which the cable sets, and a position chosen for full load must still fit when the load is light.

## Worked example

T1 of the course network in the base case; every value is assumed.

1. Connection: each 11 kV winding carries 11 kV and each 400 V winding 230.9 V, a turns ratio of 47.6. The low voltage is 30° ahead.
2. In per unit T1 is 0.01 + j0.0387 pu. It delivers 31.8 kW and 19.8 kvar to bus 2.
3. By $$(r\,p + x\,q)/v$$ that costs 1.10 % of the voltage, and the solver puts bus 2 at 0.989 pu.
4. Bus 3 stands at 0.951 pu: just inside the band.
5. One tap step of 2.5 % down, to position −1, raises bus 2 to 1.015 pu and bus 3 to 0.978 pu.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_transformer.py
python labs/power-systems/ps_transformer.py --tap -1
python labs/power-systems/ps_transformer.py --load-power 50e3
```

The script needs only Python and takes the voltages from the shared solver `labs/power-systems/ps_network.py`.

Predict first: the third command raises the load to 50 kW. Which tap positions still keep every bus inside the band?

## Check yourself

1. A Dyn11 transformer joins 20 kV to 400 V. What is its turns ratio?
2. A transformer is marked Yd1. How are its windings connected, and how does the low voltage lie against the high voltage?
3. T1 carries its rated 100 kVA at a power factor of 0.8 lagging, at nominal voltage. About what voltage does it cost?
4. The 11 kV network has three wires and no neutral. Why can T1 still feed a load between one line and the neutral?
5. The tap is set to position +1 in the base case. Where do bus 2 and bus 3 stand, and which leaves the band?

<details><summary>Answers</summary>

1. Each 20 kV winding carries 20 kV and each 400 V winding 230.9 V: 20 000 / 230.9 = 86.6.
2. A star on the high-voltage side and a delta on the low-voltage side. One o'clock is 30° behind: the low voltage lags the high voltage by 30°.
3. $$(r\,p + x\,q)/v$$ with 0.8 pu, 0.6 pu and $$v$$ = 1 pu: 0.01 × 0.8 + 0.0387 × 0.6 = 3.1 %.
4. The current of that load returns in the neutral conductor to the star point of the 400 V windings. On the limb of that phase the delta winding balances it with a current that flows between two of the three lines, so no fourth wire is needed on the 11 kV side.
5. Bus 2 at 0.964 pu and bus 3 at 0.925 pu. Bus 3 is below the band; bus 2 is still inside.

</details>

## Where AIPE uses this

No AIPE tool places a three-phase transformer in a network yet. The tap positions and the vector group of T1 are part of the running design in `labs/power-systems/network_design.py`.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Lines and cables: resistance, reactance and voltage drop](../ac-power-networks/lines-and-cables.md). Next: [The synchronous generator in the network: a voltage behind a reactance](synchronous-generator-in-the-network.md).
