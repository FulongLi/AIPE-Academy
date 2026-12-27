# dq models of AC machines: the machine as two DC circuits

> Module: `md.machine-dq-models` · dq models of AC machines, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/machines-and-drives/md_machine_dq.py`

The phase quantities of an AC machine alternate. Seen from axes fixed to the rotor they stand still, and the machine becomes two circuits with steady voltages and currents.

## What you will be able to do

- Apply the transform of the inverter lessons to a machine, with the rotor angle and a stated convention.
- Write the dq voltage equations of the permanent-magnet machine, name their three kinds of term, and split the torque into magnet torque and reluctance torque.
- Say what changes for the induction machine: with no magnet, a stator current builds its flux, which follows with the rotor time constant.

## The key picture

![Two circuits, one above the other. Each leads from two terminals through a resistor and an inductor to a highlighted controlled voltage source that closes it. The source of the upper circuit, for the d axis, has its plus sign at the bottom; that of the lower circuit, for the q axis, has it at the top](../../../assets/machines-and-drives/drives-and-control/md13-circuits.svg)

*Figure 1. The two circuits of the permanent-magnet machine of the course drive.*

The machine is the permanent-magnet machine of the course drive (`labs/machines-and-drives/drive_design.py`): 8 poles, 30 N m at 3000 rpm. All its parameters are representative and assumed; they describe no product.

Each circuit holds a resistance, an inductance and a speed-dependent source; the q circuit resembles the armature of a DC machine. Motor convention: a positive current flows into the machine.

## The frame sits on the rotor

![A stator ring with three windings seen along the shaft, their axes a, b and c drawn as dashed lines. Inside, a rotor with two highlighted magnets. A violet arrow through the north pole is the d axis, a dark arrow a quarter turn ahead of it the q axis, and an arc marks the rotor angle between the axis a and the d axis](../../../assets/machines-and-drives/drives-and-control/md13-axes.svg)

*Figure 2. The axes of the stator and of the rotor at a rotor angle of 50°.*

[The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) turned three phase quantities $$x_a$$, $$x_b$$, $$x_c$$ into two with an angle $$\theta$$. That transform is used here unchanged; it is amplitude-invariant, so dq values are peak values:

$$
x_d = \tfrac23\Bigl[x_a\cos\theta
$$

$$
{} + x_b\cos\bigl(\theta - \tfrac{2\pi}{3}\bigr)
$$

$$
{} + x_c\cos\bigl(\theta + \tfrac{2\pi}{3}\bigr)\Bigr]
$$

$$
x_q = -\tfrac23\Bigl[x_a\sin\theta
$$

$$
{} + x_b\sin\bigl(\theta - \tfrac{2\pi}{3}\bigr)
$$

$$
{} + x_c\sin\bigl(\theta + \tfrac{2\pi}{3}\bigr)\Bigr]
$$

Only the angle is new: the electrical angle of the rotor instead of the angle of the source voltage. The d axis lies on the magnets' flux, the q axis a quarter of an electrical turn ahead. With $$p$$ pole pairs, an electrical angle or speed is $$p$$ times the mechanical one:

$$
\theta = p\,\theta_\mathrm{m}, \qquad \omega = p\,\omega_\mathrm{m}
$$

The space vector of the stator currents says where their field points ([Windings and the rotating field](../machine-fundamentals/windings-mmf-and-the-rotating-field.md)). In Figure 2 it points along q, at right angles to that flux.

## Three sines become two constants

![Two plots against time over one period. Above, three sinusoidal phase voltages a third of a period apart. Below, two level lines: the q-axis voltage above zero and the d-axis voltage below zero](../../../assets/machines-and-drives/drives-and-control/md13-waves.svg)

*Figure 3. The phase voltages at the rated point over one period, and the same voltages seen from the rotor.*

At 3000 rpm the phase quantities alternate at 200 Hz. The lab transforms the phase voltages, sines with a peak of 410.2 V, at every instant of a period with the rotor angle of that instant. The result does not move: −251 V on d and 324 V on q.

The phase currents, 20 A peak, become 20 A on q and nothing on d. A controller in this frame regulates constants, as a DC drive does; the price is that it must know the rotor angle at every instant.

## Three kinds of voltage

![A plane with the d-axis voltage to the right and the q-axis voltage upwards. From the origin a very short arrow and a long arrow run up the q axis, a third arrow runs from their end to the left, and a dark arrow joins the origin to the end of the chain. A dashed quarter circle lies outside it](../../../assets/machines-and-drives/drives-and-control/md13-plane.svg)

*Figure 4. The voltage in the dq plane at 3000 rpm, built from its terms. On the AIPE website the speed can be changed.*

In each phase, $$v = R\,i + d\lambda/dt$$ with the flux linkage $$\lambda$$. On the rotor axes the flux linkages are $$L_d i_d + \psi$$ on d, with $$\psi$$ from the magnets, and $$L_q i_q$$ on q. Because the axes turn, the derivative brings the flux linkage of the other axis, times $$\omega$$, into each equation:

$$
v_d = R\,i_d + L_d\frac{di_d}{dt} - \omega L_q i_q
$$

$$
v_q = R\,i_q + L_q\frac{di_q}{dt} + \omega\,(L_d i_d + \psi)
$$

Three kinds of term appear: the resistive drop $$R\,i$$; the voltage of a changing current, $$L\,di/dt$$, zero in steady state; and the speed voltages. Of these, $$-\omega L_q i_q$$ and $$\omega L_d i_d$$ are the cross-coupling: each axis feels the current of the other. $$\omega\psi$$ is the back-EMF, on q alone.

In Figure 4 the speed voltages grow with the speed while the resistive drop stays at 10 V. Their sum must stay inside the circle of 461.9 V peak, the largest phase voltage the course inverter gives.

## Torque: magnets and reluctance

![Three lines against the d-axis current. The torque of the magnets is level. The reluctance torque is a straight line through zero that is positive for a negative d-axis current. Their sum falls from left to right](../../../assets/machines-and-drives/drives-and-control/md13-torque.svg)

*Figure 5. The torque and its two parts against the d-axis current, with 20 A on q.*

The electrical power is $$\tfrac32\,(v_d i_d + v_q i_q)$$. In steady state the resistive drops take the copper loss and the speed voltages take the power that crosses the air gap. That power, divided by the mechanical speed $$\omega_\mathrm{m} = \omega/p$$, is the torque:

$$
T = \tfrac32\,p\,\bigl(\psi\,i_q + (L_d - L_q)\,i_d\,i_q\bigr)
$$

The first part is the torque of the magnets: it needs only $$i_q$$ and is 1.5 N m/A here. The second is the reluctance torque of [Force, torque and back-EMF: one coil in a field](../machine-fundamentals/force-torque-and-back-emf.md): it exists because $$L_d$$, 6 mH, differs from $$L_q$$, 10 mH, and it is zero without $$i_d$$. With −10 A on d it adds 4.8 N m to the 30.0 N m of the magnets: 34.8 N m.

## The induction machine: the flux has to be built

![A plot against time. A dashed line steps from zero to one at time zero. A curve rises from zero, quickly at first and then ever more slowly, towards the dashed line; two dots mark it after one and after three time constants](../../../assets/machines-and-drives/drives-and-control/md13-flux.svg)

*Figure 6. The rotor flux linkage of the induction machine of the course drive after a step of its d-axis current.*

The machine of [The induction machine: slip and the equivalent circuit](../dc-and-ac-machines/induction-machine-slip-and-equivalent-circuit.md) has no magnets. Lay the d axis on its rotor flux linkage $$\psi_r$$; with the rotor inductance $$L_r = L_m + L_{lr}'$$, the d-axis current builds the flux and the q-axis current makes the torque:

$$
\psi_r = L_m\,i_d
$$

$$
T = \tfrac32\,p\,\frac{L_m}{L_r}\,\psi_r\,i_q
$$

$$
\tau_r = \frac{L_r}{R_r'}
$$

The first equation holds in steady state. When $$i_d$$ changes, the flux follows as a first-order lag with the rotor time constant $$\tau_r$$: 63.2 % after 0.224 s, 95.0 % after 0.672 s. The frame is not tied to the rotor either: it turns at the stator frequency, rotor speed plus slip frequency, 48.58 Hz + 1.42 Hz = 50 Hz at the rated point.

There the equivalent circuit gives 8.9 A on d and 17.8 A on q (peak, winding current), and the torque equation returns its air-gap torque, 49.6 N m.

## Worked example

The rated point; every value is assumed.

1. Current: 30 N m at 1.5 N m/A need 20 A on q; $$i_d$$ = 0.
2. Speed: 3000 rpm, 4 pole pairs: $$\omega$$ = 1257 rad/s.
3. d axis: no $$R\,i_d$$, so $$v_d = -\omega L_q i_q$$ = −251 V, all cross-coupling.
4. q axis: $$R\,i_q$$ = 10 V plus the back-EMF $$\omega\psi$$ = 314 V: $$v_q$$ = 324 V.
5. In all: $$\sqrt{v_d^2 + v_q^2}$$ = 410.2 V peak, 88.8 % of the inverter's 461.9 V.
6. Power: $$\tfrac32\,v_q i_q$$ = 9725 W: 300 W copper loss, 9425 W across the air gap.

A calculation with assumed, constant parameters, not a measurement.

## Try it

```sh
python labs/machines-and-drives/md_machine_dq.py
python labs/machines-and-drives/md_machine_dq.py --speed 1500
python labs/machines-and-drives/md_machine_dq.py --id -10
```

The script needs only Python; `rated`, `waves`, `against_speed`, `torque` and `induction_machine` hold this lesson's values.

Predict first: at half the rated speed and the same torque, which voltage terms halve, and which one stays?

## Check yourself

1. A machine with 3 pole pairs turns at 2000 rpm. What are its electrical angular speed and the frequency of its currents?
2. A machine has $$R$$ = 0.2 Ω, $$L_d$$ = 2 mH, $$L_q$$ = 5 mH and $$\psi$$ = 0.1 Wb. In steady state at $$\omega$$ = 500 rad/s it carries $$i_d$$ = 0 and $$i_q$$ = 30 A. Find $$v_d$$, $$v_q$$ and the peak phase voltage.
3. The machine of question 2 has 2 pole pairs. Find its torque at these currents, and with $$i_d$$ = −20 A at the same $$i_q$$.
4. Which term of the voltage equations is zero in steady state, and which one is there even when no current flows?
5. An induction machine has $$L_m$$ = 80 mH, a rotor leakage inductance of 4 mH and a rotor resistance of 0.3 Ω, both referred to the stator. Find the rotor time constant, and the time the flux needs to reach 95 % of its final value after a step of $$i_d$$.

<details><summary>Answers</summary>

1. $$\omega$$ = 3 × 2000 rpm × 2π/60 = 628.3 rad/s, and the frequency is $$\omega/2\pi$$ = 100 Hz.
2. $$v_d$$ = −500 rad/s × 5 mH × 30 A = −75 V. $$v_q$$ = 0.2 Ω × 30 A + 500 rad/s × 0.1 Wb = 6 V + 50 V = 56 V. The peak phase voltage is the root of the sum of their squares, 93.6 V.
3. With $$i_d$$ = 0 only the magnets act: $$T$$ = 1.5 × 2 × 0.1 Wb × 30 A = 9.0 N m. With −20 A on d the reluctance torque 1.5 × 2 × (2 mH − 5 mH) × (−20 A) × 30 A = 5.4 N m is added: 14.4 N m.
4. $$L\,di/dt$$ is zero, because the dq currents of a steady state are constants. The back-EMF $$\omega\psi$$ is there without any current: the magnets induce it whenever the rotor turns.
5. $$L_r$$ = 80 mH + 4 mH = 84 mH, so $$\tau_r$$ = 84 mH / 0.3 Ω = 0.28 s. The flux reaches 95 % after three time constants, 0.84 s.

</details>

## Where AIPE uses this

With the rotor angle in its transform, the current loop of [The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) regulates a machine's $$i_d$$ and $$i_q$$; its feed-forward terms cancel the speed voltages of this lesson. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- P. C. Krause, O. Wasynczuk and S. D. Sudhoff, *Analysis of Electric Machinery and Drive Systems*, 2nd edition, Wiley-IEEE Press, 2002: the chapters on reference-frame theory and on permanent-magnet AC machines.
- N. Mohan, *Advanced Electric Drives: Analysis, Control, and Modeling Using MATLAB/Simulink*, Wiley, 2014: the chapters on dq windings and on the dynamic model of the induction machine.

This lesson builds on [The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md), [Windings and the rotating field](../machine-fundamentals/windings-mmf-and-the-rotating-field.md) and [The induction machine: slip and the equivalent circuit](../dc-and-ac-machines/induction-machine-slip-and-equivalent-circuit.md). Previous: [The permanent-magnet machine: magnets, flux linkage and back-EMF](../dc-and-ac-machines/pmsm-construction-flux-and-back-emf.md). Next: [Field-oriented control of the permanent-magnet machine](field-oriented-control-of-pmsm.md).
