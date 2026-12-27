# Field-oriented control of the permanent-magnet machine

> Module: `md.foc` · Field-oriented control, lesson 1 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/machines-and-drives/md_foc_pmsm.py`

Seen from its rotor, a permanent-magnet machine is two DC circuits, and one of them makes the torque. This lesson closes two current loops in the rotor frame and a speed loop round them, and starts the drive.

## What you will be able to do

- Draw the structure: rotor angle, transforms, two current loops with decoupling, modulator and speed loop.
- Tune the current controllers and the speed controller a decade below, add decoupling and back-EMF feed-forward, and set the torque limit with anti-windup.
- Simulate a start and a torque step, and read the two currents.

## The key picture

![Block diagram: the speed reference enters a summing junction, then a speed PI controller and a limiter give the reference of the q-axis current; a second junction, two current PI controllers, a transform from dq to the three phases, the inverter and the machine follow; the currents return to the second junction through a transform from the three phases to dq, and rotor angle and speed return to the first through the position sensor](../../../assets/machines-and-drives/drives-and-control/md14-structure.svg)

*Figure 1. Field-oriented control: the speed controller asks for the q-axis current, limited to ±22.7 A peak. The position sensor gives the angle that both transforms use. Figure 2 shows the same structure as hardware, Figure 3 the two current loops with decoupling.*

The machine is the permanent-magnet machine of the course drive (`labs/machines-and-drives/drive_design.py`). All its parameters are representative and assumed; they describe no product.

In the dq model of the machine the d axis lies on the flux linkage $$\psi$$ (Wb) of the magnets. With $$p$$ pole pairs and no d-axis current, the torque $$T$$ (N m) follows the q-axis current $$i_q$$ (A):

$$
T = K_t\,i_q, \qquad K_t = 1.5\,p\,\psi
$$

Here $$K_t$$ is 1.5 N m/A, and $$i_q$$ plays the part of the armature current in [The DC drive: a current loop inside a speed loop](dc-drive-with-cascaded-control.md): the cascade is the same.

## The rotor angle sets the frame

![A diagram: a block for the inverter is joined by one line to a machine drawn as a circle; the shaft leads to a block for the position sensor on one side and to a block for the fan on the other; arrows carry the phase currents and the rotor angle down to a block for the controller, and the switching signals up to the inverter](../../../assets/machines-and-drives/drives-and-control/md14-drive.svg)

*Figure 2. The drive: inverter, machine, position sensor and controller.*

The d axis turns with the rotor, so the controller needs the rotor angle; here a position sensor measures it. The electrical angle $$\theta$$ is $$p$$ times the angle of the shaft.

With $$\theta$$, the Park transform of [The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) turns the measured phase currents into $$i_d$$ and $$i_q$$, and its inverse turns the two voltage commands into phase voltages for the modulator. All dq quantities are peak values of a phase.

The reference of $$i_d$$ is zero here; which $$i_d$$ serves the machine best is a question of its own.

## Two current loops

![Block diagram with two lines, the d axis above and the q axis below: on each a current reference, a summing junction, a PI controller, a second junction and a block one over R plus s L; each current returns to its own first junction and also leads to the second junction of the other axis](../../../assets/machines-and-drives/drives-and-control/md14-loops.svg)

*Figure 3. The two current loops, with the terms the controller adds.*

With the resistance $$R$$ (Ω), the inductances $$L_d$$ and $$L_q$$ (H) and the electrical angular frequency $$\omega = p\,\omega_\mathrm{m}$$ (rad/s), with $$\omega_\mathrm{m}$$ that of the shaft, the voltages (V) are

$$
v_d = R\,i_d + L_d\,\frac{di_d}{dt} - \omega L_q\,i_q, \qquad
v_q = R\,i_q + L_q\,\frac{di_q}{dt} + \omega\,(L_d\,i_d + \psi)
$$

Without the terms in $$\omega$$ each axis is the plant $$1/(R + sL)$$ of the dq lesson, whose rule gives the gains for a crossover $$f_{ci}$$ (Hz):

$$
K_{p,d} = 2\pi f_{ci}\,L_d, \qquad K_{p,q} = 2\pi f_{ci}\,L_q, \qquad K_i = 2\pi f_{ci}\,R
$$

For 502.5 Hz they are 18.9 Ω, 31.6 Ω and 1579 Ω/s. Of the 90° of an integrator the delay of sampling and PWM leaves 62.8° on both axes.

The controller computes the terms in $$\omega$$ from the measured currents and speed and adds them to its commands. The two with a current are the decoupling; $$\omega\psi$$ is the back-EMF, 314.2 V at rated speed, fed forward.

## What the speed does to the currents

![Lines of text and two plots against time after a step of the torque reference at 3000 rpm without decoupling: the d-axis current rises from zero to more than 2 A and decays slowly; the q-axis current rises by almost 4 A and then creeps up to its reference](../../../assets/machines-and-drives/drives-and-control/md14-coupling.svg)

*Figure 4. A torque step of 6 N m at 3000 rpm without decoupling. On the AIPE website the speed can be changed.*

In Figure 4 the speed is held and the torque reference steps up by 20 % of the rated torque. At 3000 rpm the fan load takes 16.0 A, so $$i_q$$ steps to 20.0 A. The decoupling is off; the back-EMF is still fed forward.

The step puts $$\omega L_q\,\Delta i_q$$ = 50.3 V on the d axis, and $$i_d$$ rises to 2.27 A. The zero of the PI lies on the plant pole, so the error decays only with $$L_d/R$$ = 12 ms. At the right edge $$i_d$$ is still 1.05 A; $$i_q$$ had dipped 0.56 A below its reference after its first peak.

At standstill nothing is coupled; at 500 rpm $$i_d$$ reaches 0.43 A.

## Decoupling shortens the disturbance

![Two plots against time for the same step at 3000 rpm, with decoupling drawn thick and without drawn thin: with decoupling the d-axis current rises to about 1 A and is back at zero after a millisecond, and the q-axis current reaches its reference and stays there](../../../assets/machines-and-drives/drives-and-control/md14-decoupled.svg)

*Figure 5. The same step with decoupling (thick) and without (thin).*

With decoupling the peak of $$i_d$$ only halves, to 1.08 A, but it is gone within about a millisecond. It is not zero: the terms are computed from samples and act one switching period late. They also assume $$L_d$$, $$L_q$$ and $$\psi$$ exactly known.

At 3000 rpm the step also asks for more than the inverter's 461.9 V peak. For 0.4 ms the voltage vector is scaled back to that length, its direction kept, and the integrators wait.

## The speed loop, the limit and the start

![Three plots against time for a start from standstill: the speed climbs to 3000 rpm in under a tenth of a second without overshoot; the q-axis current sits at its limit during the run-up and then falls to 16 A while the d-axis current stays at zero; the voltage climbs with the speed and stays below the limit of the inverter](../../../assets/machines-and-drives/drives-and-control/md14-start.svg)

*Figure 6. The start: the speed reference steps from standstill to 3000 rpm.*

With the inertia $$J$$ (kg m²) and the load torque $$T_L$$ (N m), the shaft obeys $$J\,d\omega_\mathrm{m}/dt = K_t\,i_q - T_L$$. As in the DC drive, the crossover $$f_{c\omega}$$ (Hz) gives the gain:

$$
K_{p\omega} = \frac{2\pi f_{c\omega}\,J}{K_t}
$$

For 50.25 Hz it is 1.26 A s/rad, with the zero at a fifth of the crossover, 10.05 Hz. On the inertia alone that zero leaves 78.7° of the 90°. At the real crossover the fan's damping raises this to 83.45°, the closed q-axis loop lags by 5.82°, and 77.6° remain.

The output, the reference of $$i_q$$, is limited to the inverter's ±22.7 A: a torque limit of 34.0 N m. Clamping, from [Cascaded loops, limits and anti-windup](../../power-electronics/modelling-and-control/cascaded-loops-limits-and-anti-windup.md), holds the integrator meanwhile.

The fan's torque grows with the square of the speed to 80 % of the rated torque at 3000 rpm, with no friction torque in the design. The reference leaves the limit after 0.072 s; the equation of motion gives 0.071 s. At first the q-axis controller asks for 720 V and gets 461.9 V.

The speed arrives without overshoot, at 16.0 A and 379.8 V; 82.1 V are left.

## Worked example

The permanent-magnet machine of the course drive; every value is assumed; currents and voltages are phase peaks.

1. Current loops at 502.5 Hz: $$K_{p,d} = 2\pi f_{ci} L_d$$ = 18.9 Ω and $$K_{p,q} = 2\pi f_{ci} L_q$$ = 31.6 Ω. Phase margin: 62.8°.
2. Speed loop at 50.25 Hz: $$K_{p\omega} = 2\pi f_{c\omega} J/K_t$$ = 1.26 A s/rad. Phase margin: 77.6° (78.7° from PI and inertia alone).
3. Start to 3000 rpm at the limit of 22.7 A: it is left after 0.072 s; the equation of motion gives 0.071 s.
4. At the end: 16.0 A and 379.8 V, inside the inverter's 461.9 V.

Loop gains and a simulation of an averaged model, not a measurement: no ripple, and an angle measured without error.

## Try it

```sh
python labs/machines-and-drives/md_foc_pmsm.py
python labs/machines-and-drives/md_foc_pmsm.py --speed 1500
python labs/machines-and-drives/md_foc_pmsm.py --torque-step 0.1
```

The script needs only Python; `--traces` prints the curves too.

Predict first: at 1500 rpm, what becomes of the coupled voltage, the largest $$i_d$$ without decoupling, and the time at the voltage limit?

## Check yourself

1. A machine has $$L_d$$ = 2 mH, $$L_q$$ = 5 mH and 0.2 Ω. Which gains put the crossover of both current loops at 800 Hz?
2. That machine has 3 pole pairs and a flux linkage of 0.1 Wb, and runs at 2000 rpm with $$i_q$$ = 30 A and no $$i_d$$. Which terms does the controller add to the two voltage commands?
3. Its inertia is 0.002 kg m². What is its torque constant, which gain puts the crossover of the speed loop at 40 Hz, and which torque does a limit of 40 A allow?
4. With that limit and no load torque, how long does the start to 2000 rpm take?
5. Without decoupling, how much of a disturbance of $$i_d$$ is left in that machine after 10 ms?

<details><summary>Answers</summary>

1. $$K_{p,d}$$ = 2π × 800 Hz × 0.002 H = 10.1 Ω, $$K_{p,q}$$ = 2π × 800 Hz × 0.005 H = 25.1 Ω, and $$K_i$$ = 2π × 800 Hz × 0.2 Ω = 1005 Ω/s for both.
2. $$\omega$$ = 3 × 2000 rpm × π/30 = 628.3 rad/s. To the d axis: $$-\omega L_q i_q$$ = −628.3 rad/s × 0.005 H × 30 A = −94.2 V. To the q axis: $$\omega\psi$$ = 628.3 rad/s × 0.1 Wb = 62.8 V; the term with $$i_d$$ is zero.
3. $$K_t = 1.5\,p\,\psi$$ = 1.5 × 3 × 0.1 Wb = 0.45 N m/A. $$K_{p\omega}$$ = 2π × 40 Hz × 0.002 kg m² / 0.45 N m/A = 1.12 A s/rad. The limit allows 0.45 N m/A × 40 A = 18 N m.
4. $$d\omega_\mathrm{m}/dt$$ = 18 N m / 0.002 kg m² = 9000 rad/s². The speed is 2000 rpm × π/30 = 209.4 rad/s, so the start takes 209.4 rad/s / 9000 rad/s² = 0.023 s.
5. The error decays with $$L_d/R$$ = 0.002 H / 0.2 Ω = 10 ms. After one time constant $$e^{-1}$$ is left: 37 %.

</details>

## Where AIPE uses this

The current loops here are the [dq current loop of the inverter](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) with a machine as the plant. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, *Advanced Electric Drives: Analysis, Control, and Modeling Using MATLAB/Simulink*, Wiley, 2014: the chapter on vector control of permanent-magnet synchronous motor drives.
- R. Krishnan, *Permanent Magnet Synchronous and Brushless DC Motor Drives*, CRC Press, 2010: the chapters on control strategies and on the design of current and speed controllers.

This lesson builds on [The DC drive: a current loop inside a speed loop](dc-drive-with-cascaded-control.md), [The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) and [Cascaded loops, limits and anti-windup](../../power-electronics/modelling-and-control/cascaded-loops-limits-and-anti-windup.md). Previous: [dq models of AC machines: the machine as two DC circuits](space-vectors-and-machine-dq-equations.md). Next: [More torque per ampere, more speed per volt: MTPA and field weakening](mtpa-and-field-weakening.md).
