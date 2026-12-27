# The synchronous generator in the network: a voltage behind a reactance

> Module: `ps.machines` · Machines in power systems, lesson 1 of 1 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_generator.py`

A generator is where a network gets its voltage from. This lesson reduces a synchronous generator to the simplest model that answers network questions, a voltage behind a reactance, and reads its power, its excitation and its limits from that model.

## What you will be able to do

- Represent a round-rotor generator as an EMF behind its synchronous reactance and draw its phasor diagram at a given P and Q.
- Derive the power-angle relation and say what the prime mover and the excitation each control.
- Sketch the operating limits in the P-Q plane, and say which reactance stands for the machine in a fault study, a stability study and a steady-state study.

## The key picture

![A circuit: an AC voltage source, the EMF E, in series with the synchronous reactance, which carries the current I, and at the right the two terminals of the machine at bus 2 with the terminal voltage V between them](../../../assets/power-systems/machines-and-transformers/ps04-circuit.svg)

*Figure 1. One phase of a synchronous generator as the network sees it: an EMF behind the synchronous reactance.*

A synchronous generator turns in step with the network. Its field winding, fed with direct current, induces a voltage in the stator winding: the EMF $$E$$, in V. Between the EMF and the terminals lies the synchronous reactance $$x_d$$, in Ω, which sums up what the stator current does to the field.

That is the model of this lesson: a round rotor, one reactance, no resistance. With the terminal voltage $$V$$ and the current $$I$$ that the machine delivers, as the phasors of [Phasors, impedance and AC power](../../foundations/circuits/phasors-impedance-and-ac-power.md):

$$
E = V + j x_d I
$$

The machine is the generator set G of the course network: 60 kVA at 400 V, with $$x_d$$ = 1.8 pu on its own rating. Its parameters are representative and assumed, no maker's values. The lesson computes in per unit on that rating, with $$V$$ = 1 pu held by the network at bus 2.

## The phasor diagram

![A phasor diagram: the terminal voltage V along the reference axis, the current I behind it, the voltage across the reactance on the tip of V at right angles to the current, and the EMF E closing the chain at the power angle ahead of V](../../../assets/power-systems/machines-and-transformers/ps04-phasor.svg)

*Figure 2. The phasor diagram of the generator set at its rated point. On the AIPE website the EMF can be changed.*

Draw $$V$$ along the reference axis. The voltage across the reactance, $$j x_d I$$, stands on the tip of $$V$$ at right angles to the current, and $$E$$ closes the chain. The angle $$\delta$$ by which $$E$$ leads $$V$$ is the power angle.

At its rated point G delivers 48 kW at a power factor of 0.8 lagging: $$E$$ is 2.53 pu at an angle of 34.7°. With the same power and less excitation, the tip of $$E$$ slides along a horizontal line, because its height is $$x_d$$ times the active part of the current, and the angle grows.

At 1.50 pu the angle is 73.7°, and the machine absorbs 19.3 kvar where it supplied 36.0 kvar before.

## Power and angle

![Two half sine waves of power against the power angle from 0 to 180 degrees, one for the rated EMF and a lower one for a weaker EMF, with a dashed line at the power of the prime mover and a dot on each curve where it is met](../../../assets/power-systems/machines-and-transformers/ps04-power-angle.svg)

*Figure 3. Active power against the power angle for two values of the EMF.*

The height of the tip of $$E$$ is $$E\sin\delta$$, and its distance along the axis is $$E\cos\delta$$. They give the active power $$P$$ and the reactive power $$Q$$ at the terminals:

$$
P = \frac{E V}{x_d}\sin\delta, \qquad Q = \frac{E V\cos\delta - V^2}{x_d}
$$

The prime mover decides $$P$$: more torque pushes the rotor ahead, and $$\delta$$ grows until the electrical power balances it. The excitation decides $$E$$ and with it $$Q$$.

The largest power at a given EMF is $$E V / x_d$$, at 90°. Beyond it more angle gives less power, and the machine falls out of step. With the rated EMF that is 84.3 kW; with 1.50 pu it is 50.0 kW, barely above the 48 kW.

## The limits in the P-Q plane

![A plane of active power against reactive power: the allowed region is bounded by the arc of the field current, the horizontal line of the prime mover and the vertical line of steady-state stability; the circle of the stator current touches it only at the rated point, where it meets the field arc and the horizontal line](../../../assets/power-systems/machines-and-transformers/ps04-limits.svg)

*Figure 4. What bounds the operating point of the generator set, and where its rated point lies.*

Four limits apply. The stator winding carries its rated current at most: a circle of 60 kVA about the origin. The field winding carries the current of the rated EMF at most: a circle about the point $$Q = -V^2/x_d$$ with the radius $$E V/x_d$$.

The prime mover gives 48 kW at most: a horizontal line. And the power angle stays below 90°, which in this model is a vertical line at 33.3 kvar absorbed.

Here the field arc, the line of the prime mover and the stability line enclose the region. The stator circle only touches it, at the rated point, where three limits meet. A machine with a larger prime mover would reach the stator limit first.

## Three reactances and an inertia constant

![Three horizontal bars: the subtransient reactance, the smallest, for a fault study; the transient reactance for a stability study; the synchronous reactance, the largest, for a steady-state study](../../../assets/power-systems/machines-and-transformers/ps04-reactances.svg)

*Figure 5. The three reactances of the generator set and the study each one serves.*

The synchronous reactance holds in steady state only. In the first cycles after a short circuit the flux in the rotor cannot change, and the machine acts as a voltage behind a much smaller reactance: the subtransient reactance $$x_d''$$, here 0.15 pu. During the swing that follows, the transient reactance $$x_d'$$, here 0.25 pu, stands for it.

The voltage behind either one is the voltage that stood behind that reactance just before the event. It is close to the terminal voltage, far from the 2.53 pu behind $$x_d$$.

So a fault study takes $$x_d''$$, a stability study $$x_d'$$ and a steady-state study $$x_d$$. How fast the rotor speeds up or slows down is set by the inertia constant $$H$$, in s: the kinetic energy $$W_k$$ of the rotating masses at rated speed, in J, over the rated apparent power $$S_r$$, in VA:

$$
H = \frac{W_k}{S_r}
$$

With 1.0 s, G holds 60 kJ.

## Worked example

The generator set G on bus 2, in per unit on its own 60 kVA; every value is assumed.

1. It delivers 48 kW at a power factor of 0.8 lagging: $$P$$ = 0.8 pu and $$Q$$ = 0.6 pu, which is 36.0 kvar supplied.
2. The apparent power equals the rating, so the current is 1 pu: 86.6 A RMS in each phase, 36.9° behind the voltage.
3. The voltage across the reactance is j1.8 pu times that current. Added to $$V$$ = 1 pu it gives $$E$$ = 2.08 + j1.44 pu.
4. Its magnitude is 2.53 pu, or 1012 V line-to-line RMS, and the power angle is 34.7°.
5. The largest power this EMF can carry is 1.405 pu, or 84.3 kW, at 90°.
6. Check: 1.405 pu times the sine of 34.7° is 0.8 pu.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_generator.py
python labs/power-systems/ps_generator.py --power 24e3
python labs/power-systems/ps_generator.py --power 24e3 --power-factor 1.0 --no-sweep
```

The script needs only Python. It checks the power-angle relation against the power it started from, and that the rated point lies on three limits.

Predict first: the second command halves the power at the same power factor. Does the EMF halve as well?

## Check yourself

1. G delivers 24 kW at a power factor of 1. Find the EMF and the power angle.
2. With the rated EMF, G delivers 30 kW. Find the power angle and the reactive power.
3. Why does the tip of the EMF move along a horizontal line when the excitation changes at constant power?
4. How much reactive power can G supply at no active power, and which limit binds there?
5. How much kinetic energy does G hold at rated speed, and how much does a machine of 500 kVA with an inertia constant of 2 s hold?

<details><summary>Answers</summary>

1. $$P$$ = 0.4 pu and $$Q$$ = 0, so $$E$$ = 1 + j0.72 pu: 1.232 pu at 35.8°.
2. $$\sin\delta = 0.5 \times 1.8 / 2.53$$, so the angle is 20.8°. Then $$Q = (2.53\cos\delta - 1)/1.8$$ = 0.758 pu, or 45.5 kvar supplied.
3. The height of the tip is $$E\sin\delta = x_d P / V$$. With the power and the terminal voltage fixed it cannot change; only the distance along the axis does, and with it the reactive power.
4. On the field limit at $$P$$ = 0: $$(2.53 - 1)/1.8$$ = 0.850 pu, or 51.0 kvar. The stator would allow 60 kvar, so the field current binds.
5. $$1.0\ \mathrm{s} \times 60\ \mathrm{kVA}$$ = 60 kJ, and $$2\ \mathrm{s} \times 500\ \mathrm{kVA}$$ = 1000 kJ.

</details>

## Where AIPE uses this

No AIPE tool models a synchronous generator yet. The generator set of this lesson belongs to the course network in `labs/power-systems/network_design.py`.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Transformers in the network: connections, vector groups and taps](three-phase-transformer-connections.md). Next: [The power-flow problem and the bus admittance matrix](../network-analysis/power-flow-problem-and-bus-admittance.md).
