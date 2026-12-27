# The synchronous machine: a rotor locked to the field

> Module: `md.synchronous-machines` · Synchronous machines, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/machines-and-drives/md_synchronous_machine.py`

A synchronous machine has a rotor with a field of its own, which turns exactly as fast as the field of the stator. Power-system studies use a network model of it: an EMF behind its synchronous reactance, with the angle between EMF and terminal voltage as its power angle. This lesson says where that EMF and reactance come from, and adds the torque of a rotor whose two axes differ.

## What you will be able to do

- Explain how the fields of rotor and stator make a torque that depends on their angle, and why the rotor must turn at synchronous speed.
- Say where the EMF and the synchronous reactance of the network model come from, and add the reluctance torque of a rotor whose two axes differ.
- Describe the machine as a motor: excitation and power factor, starting and synchronising.

## The key picture

![A machine seen along the shaft: a stator ring, a round rotor with two buried magnets, and three arrows from the centre: the field of the rotor along the magnets' axis, the field of the stator currents a quarter turn ahead of it, and their sum between the two](../../../assets/machines-and-drives/dc-and-ac-machines/md11-fields.svg)

*Figure 1. The fields in the permanent-magnet machine of the course drive at its rated point.*

The stator of [Windings and the rotating field](../machine-fundamentals/windings-mmf-and-the-rotating-field.md) makes a field that turns at synchronous speed. The rotor carries magnets, or a winding fed with direct current: a field fixed to it. The two fields pull on each other like two magnets, with a torque that depends on their angle.

The machine is the permanent-magnet machine of the course drive, at 3000 rpm and 200 Hz. All its parameters are representative and assumed; they describe no product. Voltages and currents are peak values of one phase, angles electrical, torques air-gap torques.

## Torque only in step

![A plot against time: a level line for a rotor in step, whose pull stays at its largest value, and a sine wave for a rotor at standstill, whose pull is forwards and backwards in turn and averages to zero](../../../assets/machines-and-drives/dc-and-ac-machines/md11-in-step.svg)

*Figure 2. The pull between the two fields with the rotor in step and with the rotor at standstill.*

If the rotor turns as fast as the stator field, the angle between the fields stays and the torque is steady. At any other speed the angle runs on, the pull keeps changing sign, and the mean torque is zero: the machine has one speed, the synchronous speed.

So a synchronous motor cannot start on a fixed frequency: at standstill on 200 Hz the pull reverses every 2.5 ms. It runs up as an induction motor, by a rotor cage, and pulls into step; or an inverter raises the frequency from zero.

## Where the EMF and the reactance come from

![A circuit of one loop: two terminals with the voltage V and the current I into the machine, then the winding resistance, a reactance for the leakage field, a reactance for the field across the air gap, and a source, the EMF E](../../../assets/machines-and-drives/dc-and-ac-machines/md11-circuit.svg)

*Figure 3. One phase of the star equivalent of a round-rotor machine, as a motor: the current is counted into the machine. With two different axes there is one such relation per axis.*

The network model of the synchronous machine is an EMF behind the synchronous reactance. The EMF $$E$$ is the voltage that the turning field of the rotor induces in a stator winding. With the rotor's flux linkage $$\psi$$ and the electrical angular frequency $$\omega$$:

$$
E = \omega\,\psi
$$

Here 0.25 Wb gives 314 V.

The reactance is the stator's own field. Its currents make a field across the air gap and a leakage field, and both induce a voltage in their own winding: $$X = \omega\,(L_m + L_l)$$.

## Two axes, two reactances

![Three rotors inside a stator ring, each with a d axis to the right and a q axis upwards: a round rotor with its field winding in slots, a rotor with two salient poles and a coil round each, and a round rotor with two magnets buried across the d axis](../../../assets/machines-and-drives/dc-and-ac-machines/md11-rotors.svg)

*Figure 4. Three kinds of rotor and their two axes.*

The d axis lies along the field of the rotor, the q axis a quarter turn ahead. A round rotor offers the stator's field the same path on both, so one reactance is enough. If the paths differ, each axis has its own: $$X_d = \omega L_d$$ and $$X_q = \omega L_q$$.

Salient poles have a narrow gap under them and a wide one between them, so $$X_d$$ is the larger. Buried magnets act like a gap in the path of the d axis, so $$X_d$$ is the smaller: 7.5 Ω against 12.6 Ω.

## Two torques against the load angle

![Above, a sketch of the rotor with an arrow for its field and a second arrow, ahead of it by the load angle, for the sum of the fields; below, three curves against the load angle: a half sine wave, a full sine wave of twice the angle that starts negative, and their sum, which peaks beyond a quarter turn](../../../assets/machines-and-drives/dc-and-ac-machines/md11-load-angle.svg)

*Figure 5. The torque of the excitation, the reluctance torque and their sum, here at a load angle of 105°, the step with the largest sum. On the AIPE website the load angle can be changed.*

The terminal voltage $$V$$ belongs to the sum of the two fields, the EMF to the rotor's alone. The load angle $$\delta$$ by which $$V$$ leads $$E$$ is, the small resistance apart, the angle from the rotor's field to that sum: 37.8° at the rated point, not the 90° between the fields of rotor and stator currents in Figures 1 and 2. It is the power angle of the network model, positive in a motor; in a generator $$E$$ leads $$V$$ and it is counted the other way.

With $$p$$ pole pairs, a voltage of fixed size and no winding resistance, the torque is

$$
T = \frac{3p}{2\omega}\Bigl[\frac{E V}{X_d}\sin\delta
$$

$$
{} + \frac{V^2}{2}\left(\frac{1}{X_q} - \frac{1}{X_d}\right)\sin 2\delta\Bigr]
$$

The first term is the torque of the excitation: the power-angle curve of the network model. The second needs no rotor field: it is the reluctance torque of [Force, torque and back-EMF: one coil in a field](../machine-fundamentals/force-torque-and-back-emf.md).

With buried magnets its factor is negative, so it takes away below 90° and adds beyond, and the sum peaks past 90°. With the two reactances exchanged, as on salient poles, the sum would peak at 61.6°.

Beyond the peak, 112.0° here, a machine on a fixed voltage and frequency falls out of step. An inverter that sets the current by the rotor's position cannot let that happen.

## As a motor: excitation and power factor

![A phasor diagram: an arrow up the q axis for the EMF, on its tip an arrow to the left for the drop in the q-axis reactance, and an arrow from the origin to the end of that chain for the terminal voltage, which leads the EMF by the load angle](../../../assets/machines-and-drives/dc-and-ac-machines/md11-rated.svg)

*Figure 6. The voltages of one phase at the rated point, with the resistance of the winding.*

At the rated point the whole current of 20.0 A lies on the q axis, in phase with $$E$$. The drop in $$X_q$$, 251 V, stands at right angles to it, and $$V$$ leads $$E$$ by 37.8°. The current lags the voltage by that angle, so the power factor is 0.790 lagging: the motor takes reactive power.

A wound rotor can change that: more field current raises $$E$$, and an over-excited motor supplies reactive power. With magnets the speed fixes $$E$$, and only the stator current can shift the power factor.

## Worked example

The course machine as a synchronous machine at 200 Hz; every value is assumed.

1. EMF: the flux linkage of the magnets gives $$E$$ = 314 V.
2. Reactances: $$X_d$$ = 7.5 Ω and $$X_q$$ = 12.6 Ω.
3. With $$V$$ = 410.2 V the torque of the excitation peaks at 81.6 N m, at 90°; the reluctance torque has an amplitude of 21.3 N m and a negative sign.
4. The sum peaks at 90.5 N m, at 112.0°.
5. That point would take 69.1 A; the drive allows 22.7 A.
6. Check: at the rated point's 37.8° the formula gives 29.4 N m, the model with resistance 30 N m.

Model results from assumed parameters, not a measurement: the angle curves neglect resistance and saturation.

## Try it

```sh
python labs/machines-and-drives/md_synchronous_machine.py
python labs/machines-and-drives/md_synchronous_machine.py --load-angle 90
python labs/machines-and-drives/md_synchronous_machine.py --voltage 205
```

The script needs only Python. The values are in `emf`, `reactances`, `torque_terms`, `peak`, `exchanged` and `rated_point`.

Predict first: the third command halves the voltage. What happens to each torque's peak, and which way does the peak of their sum move?

## Check yourself

1. A synchronous motor with three pole pairs runs on 50 Hz. How fast does it turn, and how fast with twice the load?
2. A round-rotor machine with two pole pairs runs on 50 Hz with $$E$$ = 300 V, $$V$$ = 400 V and a reactance of 10 Ω, as peak values of one phase. Find its largest torque and the load angle there.
3. One rotor has $$X_d$$ = 5 Ω and $$X_q$$ = 10 Ω, another the reverse. For each, find the factor of the reluctance term and say on which side of 90° the sum peaks.
4. A rotor without any field of its own has $$X_d$$ = 20 Ω and $$X_q$$ = 8 Ω, with two pole pairs, on 400 V peak and 50 Hz. Find the largest torque and its load angle.
5. At its rated point the course machine takes 9.72 kW and 12.31 kVA. Find the power factor. Does the machine take reactive power or supply it?

<details><summary>Answers</summary>

1. 60 × 50 / 3 = 1000 rpm, both times: the load changes the load angle, not the speed.
2. $$3p/(2\omega)$$ = 0.00955 and $$EV/X$$ = 12000 W: 114.6 N m, at 90°.
3. 1/10 − 1/5 = −0.1 S: beyond 90°. The reverse gives +0.1 S: before 90°.
4. Only the reluctance term is left: 0.00955 × (400² / 2) × (1/8 − 1/20) = 57.3 N m, at 45°.
5. 9.72 / 12.31 = 0.790. The current lags the voltage, so the machine takes reactive power.

</details>

## Where AIPE uses this

A drive of a permanent-magnet machine is tuned with the EMF and the two reactances. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. E. Fitzgerald, C. Kingsley and S. D. Umans, *Electric Machinery*, 6th edition, McGraw-Hill, 2003: the chapter on synchronous machines.
- S. J. Chapman, *Electric Machinery Fundamentals*, 5th edition, McGraw-Hill, 2012: the chapters on synchronous generators and synchronous motors.

This lesson builds on [Windings and the rotating field](../machine-fundamentals/windings-mmf-and-the-rotating-field.md) and on [The synchronous generator in the network: a voltage behind a reactance](../../power-systems/machines-and-transformers/synchronous-generator-in-the-network.md), which teaches the phasor diagram and the power angle of the network model. Previous: [Volts-per-hertz control: changing the speed and keeping the flux](../drives-and-control/volts-per-hertz-control.md). Next: [The permanent-magnet machine: magnets, flux linkage and back-EMF](pmsm-construction-flux-and-back-emf.md).
