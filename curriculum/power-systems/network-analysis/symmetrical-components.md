# Symmetrical components: three balanced sets for one unbalanced one

> Module: `ps.faults` · Fault analysis and symmetrical components, lesson 2 of 3 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_sequence.py`

One phase of the star equivalent stands for a network only while its three phases carry the same thing. A load on one phase or a fault on one phase breaks that. This lesson gives the method that brings the single-phase circuit back: three of them instead of one.

## What you will be able to do

- Decompose three unbalanced phasors into positive-, negative- and zero-sequence sets and put them together again.
- Explain why a symmetrical network splits into three independent sequence networks, and draw those of the course network.
- Say how the transformer connection and the earthing shape the zero-sequence network, and compute the unbalance of a set of voltages or currents.

## The key picture

![Four phasor pictures: one arrow for a current on phase a alone, and beside it the positive-sequence set, the negative-sequence set and the zero-sequence set, each of three arrows a third as long](../../../assets/power-systems/network-analysis/ps08-decomposition.svg)

*Figure 1. A current on phase a alone, and the three balanced sets that add up to it.*

Any three phasors of one frequency are the sum of three sets, each balanced in its own way.

In the positive-sequence set the phasors are equal and follow one another by 120° in the order a, b, c, as in normal operation. In the negative-sequence set the order is a, c, b. In the zero-sequence set the three phasors are equal and point the same way.

The picture takes a thought experiment from [Transformers in the network: connections, vector groups and taps](../machines-and-transformers/three-phase-transformer-connections.md): the 64.2 A of the load of the course network (64.15 A before rounding), RMS at nominal voltage, on phase a alone. Each of its three sets is 21.4 A in every phase.

The course network is representative and assumed: it describes no real site, and what is computed from it is a model result, not a measurement.

## Taking a set apart and putting it together

![Three chains of arrows drawn tip to tail: for phase a three arrows in one line that reach the full current, for phases b and c three arrows that close a triangle](../../../assets/power-systems/network-analysis/ps08-sum.svg)

*Figure 2. The three sequence currents of each phase, added tip to tail.*

The tool is the operator $$a = 1\angle 120°$$, a complex number that turns a phasor by 120° ([Complex numbers for AC circuits](../../foundations/circuits/complex-numbers-for-ac-circuits.md)). Then $$a^2 = 1\angle 240°$$ and $$1 + a + a^2 = 0$$.

Let $$I_a$$, $$I_b$$, $$I_c$$ be the phasors of the three line currents, in A. The zero-, positive- and negative-sequence components of phase a, $$I_0$$, $$I_1$$ and $$I_2$$ in A, are

$$
I_0 = \frac{I_a + I_b + I_c}{3}
$$

$$
I_1 = \frac{I_a + a I_b + a^2 I_c}{3}
$$

$$
I_2 = \frac{I_a + a^2 I_b + a I_c}{3}
$$

The components of phases b and c are those of phase a turned, so the way back is

$$
I_a = I_0 + I_1 + I_2
$$

$$
I_b = I_0 + a^2 I_1 + a I_2
$$

$$
I_c = I_0 + a I_1 + a^2 I_2
$$

Voltages are treated alike. The sum of the three currents is $$3 I_0$$: the current in the neutral.

## Why a symmetrical network splits into three

![A circuit of three conductors, each with the impedance Z and the same current, joined at the right, and one return conductor with the impedance Zn that carries three times that current back](../../../assets/power-systems/network-analysis/ps08-return.svg)

*Figure 3. Three equal conductors with a common return, carrying zero-sequence currents.*

A network is symmetrical when its three phases are built alike. A current of one sequence then causes voltages of that sequence only, so each sequence has a single-phase circuit of its own, with voltage $$V$$ in V and impedance $$Z$$ in Ω:

$$
V_1 = Z_1 I_1
$$

$$
V_2 = Z_2 I_2
$$

$$
V_0 = Z_0 I_0
$$

The impedances need not be equal. Positive- and negative-sequence currents add up to zero and need no return. Zero-sequence currents come back together through the neutral or the earth, with impedance $$Z_n$$:

$$
Z_0 = Z + 3 Z_n
$$

In lines, cables and transformers, which do not rotate, $$Z_2 = Z_1$$. A rotating machine differs: a negative-sequence current makes a field that turns against the rotor, and the machine answers with its own reactance.

## The sequence networks of the course network

![Three circuits from a reference bar to bus 3: the positive-sequence network with a source, the grid, T1 and cable A; the negative-sequence network without the source; the zero-sequence network, in which the grid is cut off and T1 is joined to the reference](../../../assets/power-systems/network-analysis/ps08-networks.svg)

*Figure 4. The positive-, negative- and zero-sequence network of the course network, seen from bus 3.*

The positive-sequence network is the impedance diagram of [The network in per unit](../ac-power-networks/per-unit-network-and-single-line-diagram.md): from the source to bus 3 it has 0.09 + j0.0637 pu. Sources produce positive-sequence voltage only, so the negative-sequence network has the same impedances and no source.

The zero-sequence network depends on the connections. The earthed star point of T1 gives zero-sequence current a way back, and the delta winding lets the balancing current circulate, so T1 is joined to the reference. No zero-sequence current leaves the delta, so the network stops there and the grid is out of reach.

The design assumes the positive-sequence impedance for T1 and 4 times it for the cable: 0.33 + j0.1187 pu at bus 3. A star point that is not earthed would open this network; one earthed through an impedance $$Z_n$$ adds $$3 Z_n$$.

## How unbalanced is a set

![Four phasor pictures for phase a at 0.5 times the current of the other two: the three line currents, a large positive-sequence set, and small negative- and zero-sequence sets that point against phase a](../../../assets/power-systems/network-analysis/ps08-unbalance.svg)

*Figure 5. Three line currents and their sequence sets. On the AIPE website the current of phase a can be changed.*

A common measure of unbalance $$u$$ is the negative-sequence magnitude over the positive-sequence one, in per cent:

$$
u = \frac{\lvert I_2 \rvert}{\lvert I_1 \rvert}
$$

In the figure phases b and c carry 64.2 A and phase a 0.5 times that: 53.5 A of positive and 10.7 A of negative sequence, an unbalance of 20.0 %. With phase a open it is 50.0 %.

The same ratio of voltages matters to machines, which a small negative-sequence voltage heats. Grid codes therefore limit the voltage unbalance a connection may cause.

## Worked example

The 64.2 A of the load, RMS at nominal voltage, on phase a alone; every value is assumed.

1. The set: $$I_a$$ = 64.2 A on the reference, $$I_b = I_c = 0$$.
2. Zero sequence: the sum divided by 3, 21.4 A.
3. With $$I_b = I_c = 0$$ the operator has nothing to turn: positive and negative sequence are 21.4 A too, all in phase with $$I_a$$.
4. Back together: phase a holds 3 × 21.4 A = 64.2 A. Phase b holds 21.4 A times $$1 + a^2 + a$$, which is zero, and so does phase c.
5. Unbalance: negative over positive, 100.0 %. The neutral carries $$3 I_0$$ = 64.2 A.
6. Behind T1 the zero sequence stays in the delta. From 400 V to 11 kV, Dyn11 turns the positive sequence back by 30° and the negative forward by 30° ([Transformers in the network](../machines-and-transformers/three-phase-transformer-connections.md)). So the two, 0.778 A each after scaling by 400 V / 11 kV, add up to 1.35 A in two of the 11 kV lines and cancel in the third.
7. Seen from bus 3, the positive- and negative-sequence impedance is 0.09 + j0.0637 pu, a magnitude of 0.110 pu. The zero-sequence network stops at the delta of T1: 0.33 + j0.1187 pu, or 0.351 pu.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_sequence.py
python labs/power-systems/ps_sequence.py --magnitudes 64.2 64.2 0
python labs/power-systems/ps_sequence.py --magnitudes 230 230 207 --unit V --no-sweep
```

The script needs only Python and checks itself against the running design in `labs/power-systems/network_design.py`.

Predict first: the second command loads phases a and b and leaves phase c open. Is the unbalance larger or smaller than with the load on phase a alone?

## Check yourself

1. Three currents of 10 A are in phase with one another. What are their sequence components?
2. Phases a and b carry 64.2 A at their balanced angles and phase c is open. Find the three sequence magnitudes and the unbalance.
3. Three phase voltages of 230 V, 230 V and 207 V stand at their balanced angles. What is their unbalance?
4. Why is the grid absent from the zero-sequence network seen from bus 3?
5. Cable B has 0.04 + j0.01 pu. Find the zero-sequence impedance seen from bus 4.

<details><summary>Answers</summary>

1. $$I_0$$ = 10 A. $$I_1$$ and $$I_2$$ hold the factor $$1 + a + a^2$$ and are zero: the set is pure zero sequence.
2. $$I_1 = (I_a + a I_b)/3$$ with $$I_b = a^2 I_a$$ and $$a^3 = 1$$: two thirds of 64.2 A, 42.8 A. $$I_2 = (1 + a) I_a / 3$$ and $$I_0 = (1 + a^2) I_a / 3$$ have the magnitude 21.4 A each. The unbalance is 50.0 %, smaller than with one phase loaded.
3. $$V_1$$ is the mean, 222.3 V. $$V_2$$ $${} = (230 + 230 a + 207 a^2)/3$$ $${} = -23 a^2/3$$, a magnitude of 7.7 V. The unbalance is 3.4 %.
4. Zero-sequence current needs a return. The delta winding of T1 has three terminals and no return on the 11 kV side, so no zero-sequence current passes into the grid. Seen from 400 V the delta lets the current circulate, which joins T1 to the reference.
5. T1 with its positive-sequence value plus 4 times cable B: 0.01 + j0.0387 plus 0.16 + j0.04, which is 0.17 + j0.0787 pu, a magnitude of 0.187 pu.

</details>

## Where AIPE uses this

No AIPE tool computes symmetrical components yet. The zero-sequence assumptions of the course network stand in `labs/power-systems/network_design.py`. [Unbalanced faults: one phase to earth, two phases, two phases to earth](unbalanced-faults.md) connects the three networks of this lesson at a fault.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Three-phase faults and the short-circuit level](symmetrical-fault-currents.md). Next: [Unbalanced faults: one phase to earth, two phases, two phases to earth](unbalanced-faults.md).
