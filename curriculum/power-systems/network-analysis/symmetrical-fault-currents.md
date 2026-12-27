# Three-phase faults and the short-circuit level

> Module: `ps.faults` · Fault analysis and symmetrical components, lesson 1 of 3 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_faults.py`

A fault joins conductors that should stay apart. This lesson computes the current of a three-phase fault at each bus of the course network, and its course over time.

## What you will be able to do

- Reduce the network seen from a fault to one source behind one impedance and compute the fault current.
- State the strength of a bus as a short-circuit power, and add what a generator contributes through its subtransient reactance and a converter through its current limit.
- Sketch the fault current over time: the decaying offset and what sets its time constant.

## The key picture

![Two circuits side by side. On the left a source of 1 per unit feeds the grid reactance, the transformer impedance and the impedance of cable A in series, and a fault joins bus 3 to the reference. On the right the same source feeds one impedance, the sum of the three, and the same fault.](../../../assets/power-systems/network-analysis/ps07-equivalent.svg)

*Figure 1. A three-phase fault at bus 3: the path from the source, and the same reduced to one source behind one impedance.*

A three-phase fault joins all three phases. It is balanced, so one phase of the star equivalent describes it, and there the fault is a wire from the bus to the reference.

Before the fault every bus is close to nominal voltage, and the load current is small beside the fault current. Neglect the load: every source is 1 pu, and between source and fault lies a chain of impedances, which [The network in per unit](../ac-power-networks/per-unit-network-and-single-line-diagram.md) added along each path.

Seen from the fault, the network is one source behind one impedance $$z = r + jx$$, in pu: its Thévenin equivalent. All parameters are representative and assumed, and every result is a model result, not a measurement.

## Fault current and short-circuit power

![Three horizontal bars with two scales, kiloamperes below and megavolt-amperes above: bus 2 has the largest fault current and short-circuit power, bus 4 less, bus 3 at the end of the longer cable the least.](../../../assets/power-systems/network-analysis/ps07-buses.svg)

*Figure 2. Fault current from the grid at the three 400 V buses, and the same stated as a short-circuit power.*

The fault current $$I_{sc}$$, in A, RMS and symmetrical, is the voltage before the fault over the magnitude of that impedance. In per unit it is $$i_{sc}$$:

$$
i_{sc} = \frac{1}{\lvert z \rvert}, \qquad I_{sc} = i_{sc}\,I_b
$$

$$I_b$$ is the base current, 144.34 A at 400 V on 100 kVA. The strength of a bus is stated as its short-circuit power $$S_{sc}$$, in VA: the fault current times the nominal line-to-line voltage $$V_n$$ before the fault. With the base power $$S_b$$:

$$
S_{sc} = \sqrt{3}\,V_n I_{sc} = \frac{S_b}{\lvert z \rvert}
$$

No such power flows: the voltage at the fault is zero, and $$S_{sc}$$ is the impedance behind a bus stated as a power. A strong bus has a large $$S_{sc}$$: a load moves its voltage little, and a fault draws a large current.

## What a generator set and a converter add

![A circuit with an upright busbar, bus 2, and a fault from it to the reference. Three branches reach the busbar: the grid with the transformer, a source behind an impedance; the generator set, a source behind its subtransient reactance; and the converter behind cable B, a current source at its limit.](../../../assets/power-systems/network-analysis/ps07-sources.svg)

*Figure 3. A fault at bus 2 and the three sources that feed it.*

A running generator set is a second source at bus 2. [The synchronous generator in the network](../machines-and-transformers/synchronous-generator-in-the-network.md) gave it three reactances. In the first cycles the voltage behind the subtransient reactance $$x_d''$$ stays close to the terminal voltage before the fault, so the set is 1 pu behind $$x_d''$$: 0.15 pu on its 60 kVA, 0.25 pu on the common base.

Its current then decays to the level of the transient reactance $$x_d'$$ and at last of the synchronous reactance $$x_d$$; the design holds no time constants, so no curve is given.

A converter is no voltage behind an impedance: its control limits the current to protect the switches, so it feeds a fault with little more than its rated current. Here the limit is an assumed 1.2 times its rated 16.04 A (11.11 kVA at 400 V, from the inverter lessons).

## The fault current over time

![Two plots over three cycles. In each, a sine wave, a decaying dashed offset that starts at plus one, and their sum, the fault current, which starts at zero. At bus 2 the offset lasts for more than a cycle and lifts the first peak to about one and a half; at bus 3 it is gone within half a cycle.](../../../assets/power-systems/network-analysis/ps07-offset.svg)

*Figure 4. Fault current of one phase for the instant that gives the largest offset, at bus 2 and at bus 3.*

The path is a resistance and an inductance in series, and the current in an inductance cannot jump: the R-L transient of [Capacitors, inductors and RC/RL transients](../../foundations/circuits/capacitors-inductors-and-rc-rl-transients.md). It starts from its value before the fault, here zero, whatever the sinusoid asks for at that instant. A decaying offset makes up the difference:

$$
i(t) = \sqrt{2}\,I_{sc}\bigl[\sin(\omega t + \theta)
$$

$$
{} - \sin\theta\,e^{-t/\tau}\bigr]
$$

$$
\tau = \frac{x}{\omega r}
$$

$$\omega$$ is $$2\pi$$ times 50 Hz, and $$\theta$$ is the phase at the instant of the fault of the symmetrical current $$\sqrt{2}\,I_{sc}\sin(\omega t + \theta)$$. The time constant $$\tau$$, in s, is the inductance over the resistance of the path. The offset is largest in magnitude for $$\theta = \pm 90°$$ and absent for $$\theta = 0$$, and each phase has its own.

Behind the transformer the path is reactive and the offset lasts: with the largest offset the first peak at bus 2 is 1.494 times $$\sqrt{2}\,I_{sc}$$. At the end of the cable the path is resistive, and the offset, with a time constant of 2.3 ms, is gone within half a cycle.

## Where on the cable the fault is

![Two curves over the 400 metres of cable A, from bus 2 to bus 3: the fault current falls from 3.22 to 1.31 kiloamperes, and the voltage that remains at bus 2 rises from zero to about three quarters of nominal. A marker stands at the far end.](../../../assets/power-systems/network-analysis/ps07-place.svg)

*Figure 5. A fault along cable A: the current from the grid and the voltage that remains at bus 2, shown for a fault at bus 3. On the AIPE website the place of the fault can be changed.*

Along cable A every metre adds impedance, so the fault current falls. Bus 2 is the tap of a voltage divider: the voltage $$v_2$$ that remains there, in pu, is the share of the cable impedance $$z_c$$ between bus 2 and the fault.

$$
v_2 = \frac{\lvert z_c \rvert}{\lvert z \rvert}
$$

A fault at bus 2 takes its voltage, and that of every feeder, to zero. A fault at bus 3 leaves 0.748 pu at bus 2: the converter on the other feeder sees a dip, not an interruption. The feeder's relay must still act on the smallest current: of three-phase faults that at the far end, and smallest of all an [unbalanced fault](unbalanced-faults.md) there (see [overcurrent protection](overcurrent-protection-and-coordination.md)).

## Worked example

Three-phase faults in the course network, per unit on the common base. Before the fault: nominal voltage, no load; generator set off unless stated; currents RMS, symmetrical.

1. Bus 2, grid and transformer in series: 0.01 + j0.0437 pu, magnitude 0.04486 pu. The base current over it: 3.22 kA.
2. The base power over it, the short-circuit power: 2.229 MVA.
3. Bus 3, with cable A: 0.09 + j0.0637 pu, 1.31 kA and 0.907 MVA. Bus 4, with cable B: 0.05 + j0.0537 pu, 1.97 kA and 1.362 MVA.
4. Generator set running, fault at bus 2: the set contributes 577 A; the phasor sum rises by 565 A.
5. The converter, at its assumed limit, contributes 19 A.
6. Offset at bus 2: time constant 13.9 ms; first peak at the instant of the largest offset 6.80 kA.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_faults.py
python labs/power-systems/ps_faults.py --generator
python labs/power-systems/ps_faults.py --place 200 --no-sweep
```

The script needs only Python and checks its results against the running design in `labs/power-systems/network_design.py`.

Predict first: with the generator set running (second command), a fault at bus 2 gains 565 A. Does a fault at bus 3 gain more or less?

## Check yourself

1. A 400 V bus has a short-circuit power of 5 MVA. What is the fault current, and what is the impedance behind the bus in per unit on 100 kVA?
2. At bus 2 the generator set contributes 577 A and the converter 19 A. What share of the grid's 3.22 kA is each, by how much does the set raise the total, and why is the converter's part so small?
3. On the common base the three reactances of the generator set are 0.25 pu, 0.4167 pu and 3.0 pu. What current does 1 pu behind each give, and how does the last compare with the rated current of the set?
4. Find the time constant of the offset for a fault at bus 4. Why is it so much shorter than at bus 2?
5. A fault lies 200 m along cable A, where the cable up to the fault is 0.04 + j0.01 pu. Find the fault current and the voltage that remains at bus 2.

<details><summary>Answers</summary>

1. $$5\,000\,000/(\sqrt{3} \times 400)$$ = 7.22 kA, and $$100/5000$$ = 0.02 pu.
2. $$577/3218$$ = 17.9 % and $$19/3218$$ = 0.6 %. Currents add as phasors: grid and set together give 3.78 kA, 565 A or 17.6 % more than the grid alone, because the grid's path has some resistance and the set's has none. The set is a voltage behind a small reactance and gives several times its rated current. The converter is a current source, limited to 1.2 times the rated current of a rating nine times smaller than the base.
3. $$144.34/0.25$$ = 577 A, $$144.34/0.4167$$ = 346 A and $$144.34/3.0$$ = 48 A. The rated current of the 60 kVA set is 86.6 A: in the end the set gives less than its rated current.
4. $$0.0537/(2\pi \times 50 \times 0.05)$$ s = 3.4 ms, against 13.9 ms. Cable B adds four times as much resistance as reactance, so the path to bus 4 is far more resistive than the transformer alone.
5. The impedance up to the fault is that of bus 4, 0.05 + j0.0537 pu, with a magnitude of 0.07340 pu: 1.97 kA. The cable part has a magnitude of 0.04123 pu, so 0.562 pu remains at bus 2.

</details>

## Where AIPE uses this

No AIPE tool computes fault currents yet. The running design is held in `labs/power-systems/network_design.py`.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Newton-Raphson power flow: voltages, flows and losses](newton-raphson-power-flow.md). Next: [Symmetrical components: three balanced sets for one unbalanced one](symmetrical-components.md).
