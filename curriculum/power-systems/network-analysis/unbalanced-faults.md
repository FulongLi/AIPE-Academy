# Unbalanced faults: one phase to earth, two phases, two phases to earth

> Module: `ps.faults` · Fault analysis and symmetrical components, lesson 3 of 3 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_unbalanced_faults.py`

Most short circuits touch one phase or two, not all three. This lesson joins the three sequence networks of the course network in the way each kind of fault demands, and reads the currents and the voltages from the circuit that results.

## What you will be able to do

- Connect the sequence networks for each kind of fault and compute the fault currents.
- Compare the earth-fault current with the three-phase fault current, say what the earthing does to it, and find the voltages of the healthy phases.
- Say what a converter feeds into an unbalanced fault and why its negative-sequence behaviour matters.

## The key picture

![One loop from top to bottom: a voltage source of 1 per unit, the positive-sequence impedance, the negative-sequence impedance and the zero-sequence impedance in series, closed by a wire at the left; one current flows through all three](../../../assets/power-systems/network-analysis/ps09-one-phase.svg)

*Figure 1. Phase a to earth at bus 3: the three sequence networks in series.*

The lesson [Symmetrical components](symmetrical-components.md) drew three networks seen from bus 3. The positive one holds the source $$E$$, the phase voltage before the fault, behind the impedance $$Z_1$$. The negative one holds $$Z_2$$ alone, the zero one $$Z_0$$ alone; all are in per unit.

A fault is a condition on the phases. Phase a to earth means no voltage on phase a and no current in phases b and c. In sequence components, of phase a, the three currents $$I_0$$, $$I_1$$, $$I_2$$ are then equal and the three voltages add up to zero: the networks are in series.

$$
I_0 = I_1 = I_2 = \frac{E}{Z_1 + Z_2 + Z_0}, \qquad I_a = 3\,I_0
$$

Here the fault current $$I_a$$ is 0.76 kA, against 1.31 kA for the [three-phase fault](symmetrical-fault-currents.md); both are RMS values. All parameters are representative and assumed.

## Two phases, and two phases to earth

![Two circuits one above the other: for two phases, a source and the positive-sequence impedance feed the negative-sequence impedance in one loop while the zero-sequence impedance stands apart; for two phases to earth, the zero-sequence impedance is connected across the negative-sequence impedance](../../../assets/power-systems/network-analysis/ps09-two-phases.svg)

*Figure 2. Phases b and c short-circuited, without earth and with it.*

Between phases b and c no current reaches earth, so the zero network stays out. The two currents are equal and opposite, which makes $$I_2 = -I_1$$: the positive and the negative network are joined at the fault.

$$
I_1 = \frac{E}{Z_1 + Z_2}, \qquad I_b = -j\sqrt{3}\,I_1
$$

With $$Z_2 = Z_1$$ that is always 87 % of the three-phase current. When the two phases also touch earth, the zero network lies in parallel with the negative one:

$$
I_1 = \frac{E}{Z_1 + \dfrac{Z_2 Z_0}{Z_2 + Z_0}}, \qquad I_0 = -I_1\,\frac{Z_2}{Z_2 + Z_0}
$$

Three times $$I_0$$ flows to earth.

## The healthy phases

![Five arrows from one origin: three grey arrows of equal length for the voltages before the fault, and two longer coloured arrows for phases b and c during the fault, each turned away from phase a](../../../assets/power-systems/network-analysis/ps09-healthy.svg)

*Figure 3. Phase-to-earth voltages at bus 3 before and during the fault of phase a to earth.*

Each network gives its voltage at the fault: the source less the drop.

$$
V_1 = E - Z_1 I_1, \qquad V_2 = -Z_2 I_2, \qquad V_0 = -Z_0 I_0
$$

The operator $$a$$, a third of a turn, puts them together:

$$
V_b = V_0 + a^2 V_1 + a V_2, \qquad V_c = V_0 + a V_1 + a^2 V_2
$$

For the earth fault, with $$I_0$$ = 1.59 − j0.77 pu, phase b stands at 1.20 pu and phase c at 1.33 pu of the phase voltage before the fault. Whatever is connected between such a phase and earth must bear that until the fault is cleared.

## What the earthing does

![Two plots against the zero-sequence impedance of the cable from 1 to 6 times its positive-sequence impedance: above, the earth-fault current starts slightly above the dashed line of the three-phase fault current at 1 times and falls below it from there on; below, the voltages of the two healthy phases rise towards the dashed line of an isolated star point](../../../assets/power-systems/network-analysis/ps09-earthing.svg)

*Figure 4. Earth-fault current and healthy-phase voltages at bus 3. On the AIPE website the zero-sequence impedance of the cable can be changed.*

Zero-sequence current needs a way back through earth. Here that way is the star point of T1, earthed solidly; the delta winding keeps the grid out of reach. So $$Z_0$$ is T1 and the cable, and the cable's part is the uncertain one.

With a cable whose zero-sequence impedance equals its positive-sequence impedance, the earth fault draws 1.32 kA, slightly more than the three-phase fault. At 6 times it draws 0.59 kA, and a healthy phase reaches 1.43 pu.

A resistance $$R_n$$, in Ω, between star point and earth adds $$3R_n$$ to $$Z_0$$. With the star point isolated the zero network is open: this model then gives no current, and the healthy phases stand at 1.73 pu, the line-to-line voltage of 400 V. Earthing trades a current that is easy to detect against a voltage that is easy to bear.

## What a converter feeds

![Four small circuits in two columns: the grid is a voltage source behind an impedance in the positive sequence and an impedance alone in the negative sequence; the converter is a current source in the positive sequence and a grey current source, set by its control, in the negative sequence](../../../assets/power-systems/network-analysis/ps09-converter.svg)

*Figure 5. The grid and the converter of the course in the positive and the negative sequence.*

The converter at bus 4 is no impedance. It is a controlled current source, limited here to 1.2 times its rated current: 19.2 A, an assumed limit, 2.5 % of the grid's earth-fault current.

Its negative-sequence current is a matter of its control. Many controls keep the three currents balanced; the converter is then an open circuit in the negative network.

Where converters are the main source, nothing then holds the negative-sequence voltage down, and the voltages of the healthy phases differ from what the impedances predict. Protection that recognises an unbalanced fault by its negative-sequence current finds little or none. Grid codes may therefore ask for negative-sequence current in proportion to the negative-sequence voltage.

## Worked example

Faults at bus 3 of the course network, fed by the grid at nominal voltage; load neglected, no impedance in the fault. Per unit on the base of the course, currents in RMS; every value is assumed.

1. Positive and negative sequence are the path of the three-phase fault: 0.09 + j0.0637 pu each.
2. Zero sequence is T1 and cable A at 4 times its positive-sequence impedance: 0.33 + j0.1187 pu.
3. Three-phase fault, for comparison: 1.31 kA.
4. One phase to earth: the loop holds 0.51 + j0.2462 pu, a magnitude of 0.566 pu, so each sequence current is 1.77 pu.
5. The fault current is 3 times that, on a base current of 144.3 A: 0.76 kA, which is 58 % of the three-phase current.
6. Two phases: 87 % of the three-phase current, 1.13 kA.
7. Healthy phases during the earth fault: phase b at 1.20 pu and phase c at 1.33 pu of 231 V.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_unbalanced_faults.py
python labs/power-systems/ps_unbalanced_faults.py --cable-zero-sequence-ratio 1
python labs/power-systems/ps_unbalanced_faults.py --earthing-resistance 1 --no-sweep
python labs/power-systems/ps_unbalanced_faults.py --bus 2 --no-sweep
```

The script needs only Python. It holds its own transform between phases and sequence components, checks the conditions at every fault, and compares its three-phase current with the running design in `labs/power-systems/network_design.py`.

Predict first: the third command puts 1 Ω between the star point of T1 and earth, a variation of the design. Roughly what earth-fault current remains at bus 3, and where do the healthy phases stand?

## Check yourself

1. At bus 2 the positive-sequence impedance is 0.01 + j0.0437 pu and the zero-sequence impedance is that of T1, 0.01 + j0.0387 pu. Find the earth-fault current and compare it with the three-phase 3.22 kA.
2. The three-phase fault current at bus 4 is 1.97 kA. What flows in a fault between two phases there?
3. Why does the earth-fault current at bus 3 not depend on the zero-sequence impedance of the 11 kV grid?
4. With a cable at 2 times, $$Z_0$$ is 0.17 + j0.0787 pu. Find the earth-fault current at bus 3.
5. In an island fed by the converter alone, what is the largest current into a fault at bus 3, and what does an overcurrent relay set above the load current of 64.2 A make of it?

<details><summary>Answers</summary>

1. The loop holds 0.03 + j0.1262 pu, a magnitude of 0.1297 pu. $$3 \times 144.3 / 0.1297$$ = 3.34 kA: more than the three-phase fault, because the grid's reactance is not in the zero network.
2. 87 % of it: 1.70 kA.
3. The delta winding of T1 carries no zero-sequence current to its 11 kV terminals. The zero network seen from bus 3 ends at the earthed star point.
4. The loop holds 0.35 + j0.2062 pu, a magnitude of 0.406 pu. $$3 \times 144.3 / 0.406$$ = 1.07 kA.
5. 19.2 A, whatever the kind of fault. That is below the load current, so the relay does not pick up; and with balanced currents there is no negative-sequence current to measure either.

</details>

## Where AIPE uses this

No AIPE tool computes unbalanced faults yet. The sequence impedances of this lesson come from the running design in `labs/power-systems/network_design.py`, which also holds the assumed ratio of the cable's zero-sequence impedance and the assumed current limit of the converter.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Symmetrical components: three balanced sets for one unbalanced one](symmetrical-components.md). Next: [Overcurrent protection: seeing a fault and clearing it in order](overcurrent-protection-and-coordination.md).
