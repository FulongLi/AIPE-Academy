# The DC drive: a current loop inside a speed loop

> Module: `md.drive-systems` · Drive systems, lesson 2 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/machines-and-drives/md_dc_drive.py`

A machine, a converter and a load become a drive when something decides the voltage. This lesson closes two loops round the DC machine, one for its current and one for its speed, and starts it under a current limit.

## What you will be able to do

- Draw the drive (chopper, machine, load and the two loops) and say why the current loop is the inner one.
- Tune the current controller on the armature circuit and the speed controller a decade below it on the inertia, and read both phase margins.
- Set the current limit with anti-windup, and follow a start and a load step.

## The key picture

![Block diagram: the speed reference enters a summing junction, then a speed PI controller and a limiter give the current reference; a second junction, a current PI controller and the chopper give the armature voltage, from which the back-EMF is taken off; the armature turns the rest into current and the inertia turns the current into speed; the current returns to the second junction and the speed to the first](../../../assets/machines-and-drives/drives-and-control/md07-loops.svg)

*Figure 1. The two loops of the DC drive: the output of the speed controller, limited to ±16 A, is the reference of the current loop.*

The machine is the DC machine of the course drive (`labs/machines-and-drives/drive_design.py`). All its parameters are representative and assumed; they describe no product.

The structure is the cascade of [Cascaded loops, limits and anti-windup](../../power-electronics/modelling-and-control/cascaded-loops-limits-and-anti-windup.md), tuned here on a machine. The current loop is the inner one because the torque is $$k\,i$$: the current is what the speed controller needs and what must be limited. The armature is also the fast part of the plant.

## The chopper: two legs of the inverter

![A circuit: a DC-link capacitor feeds two rails, two legs of two transistors each stand between the rails, and the armature of a DC machine is joined to the midpoints of the legs; a shaft joins the machine to a block for the fan](../../../assets/machines-and-drives/drives-and-control/md07-drive.svg)

*Figure 2. The DC machine between two legs of the course inverter, on its 800 V DC link.*

Two legs form the full bridge of [Single-phase half- and full-bridge inverter](../../power-electronics/ac-dc-and-dc-ac/single-phase-inverter-and-pwm.md). With the modulation index $$M$$, between −1 and 1, and the DC-link voltage $$V_{dc}$$ (V), the mean armature voltage $$v$$ (V) is

$$
v = M\,V_{dc}
$$

The rated 400 V needs $$M$$ = 0.50. Voltage and current can each have either sign, so the drive works in all four quadrants of [The mechanical side: load, inertia and four quadrants](mechanical-load-and-four-quadrant-operation.md).

## The current loop: the armature is the plant

![Two plots against frequency: the loop gain of the current loop falls in a straight line and crosses 0 dB near 500 Hz; its phase starts at minus 90 degrees and falls with frequency, leaving a margin of about 63 degrees at the crossover; the phase of the closed loop is near zero at low frequency](../../../assets/machines-and-drives/drives-and-control/md07-current.svg)

*Figure 3. Loop gain of the current loop, and the phase of the closed loop.*

With the resistance $$R$$ (Ω), the inductance $$L$$ (H), the constant $$k$$ and the angular speed $$\omega$$ (rad/s), the armature obeys

$$
L\,\frac{di}{dt} = v - R\,i - k\,\omega
$$

From voltage to current the plant is $$1/(R + sL)$$, with a pole at 11.9 Hz. As in [The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md), the zero of the PI controller is put on that pole. The crossover frequency $$f_{ci}$$ (Hz) then fixes both gains:

$$
K_{pi} = 2\pi f_{ci}\,L, \qquad K_{ii} = 2\pi f_{ci}\,R
$$

For 502.5 Hz they are 63.1 Ω and 4736 Ω/s. The loop gain is a plain integrator, which alone would leave 90° of phase margin. The delay of sampling and PWM takes its share: 62.8° remain.

To the current loop the back-EMF $$k\,\omega$$ is a slow disturbance, and the integrator removes it.

## The speed loop: the inertia is the plant

![Two plots against time after a load step, with four lines of text above them: the speed rises by about 0.2 rad/s and returns to the rated speed within about 50 ms; the armature current falls from 12.8 A to 9.6 A](../../../assets/machines-and-drives/drives-and-control/md07-speed.svg)

*Figure 4. A load torque of 7.68 N m taken off the shaft at rated speed, with the speed loop crossing at 50.25 Hz. On the AIPE website the crossover of the speed loop can be changed.*

With the inertia $$J$$ (kg m²) and the load torque $$T_L$$ (N m), the equation of motion is

$$
J\,\frac{d\omega}{dt} = k\,i - T_L
$$

Well below its crossover the closed current loop passes its reference on unchanged, so the speed controller sees $$k/(Js)$$. Its proportional gain $$K_{p\omega}$$ follows from its crossover $$f_{c\omega}$$ (Hz):

$$
K_{p\omega} = \frac{2\pi f_{c\omega}\,J}{k}
$$

Its unit is A s/rad: the controller turns a speed error into a current reference. For 50.25 Hz it is 13.2 A s/rad. The zero lies at a fifth of the crossover, as in the cascade lesson: 10.05 Hz.

Controller and inertia alone would leave 79.6°. The closed current loop lags by 5.8° at the crossover, and 73.8° remain.

The load step of Figure 4 is the margin between the rated torque and the fan load, 20 % of the rated torque. The speed rises by 0.19 rad/s at most, and the current falls from 12.8 A to 9.6 A.

A loop at 5 Hz lets the speed move by 1.72 rad/s. One at 150 Hz holds it to 0.07 rad/s and keeps 61.8°. The decade between the loops is a reserve for what the model omits, such as the delay and the filter of a speed measurement.

## The limit, and the start

![Three plots against time for a start from standstill: the speed climbs to its reference in about two thirds of a second without overshoot; the armature current sits at 16 A during the run-up and then falls to 12.8 A; the armature voltage climbs with the speed to about 400 V](../../../assets/machines-and-drives/drives-and-control/md07-start.svg)

*Figure 5. The start: the speed reference steps from standstill to 156.7 rad/s.*

At the step the speed controller asks for far more current than the machine may carry, and the limit holds the reference at 16 A. The drive is then a current source, and the speed climbs as the equation of motion allows. The limit is left after 0.665 s; the equation of motion at a constant 16 A gives 0.656 s.

The back-EMF is now a ramp, so the current stays 0.12 A behind its reference. At the first instant the current controller asks for 1010 V, and the bridge gives its 800 V.

Clamping, as taught in the cascade lesson, stops the integrator of the speed controller while the limit acts. The speed arrives without overshoot, at 12.8 A and 395.2 V. Without anti-windup the integrator winds up: the speed runs on to 175.7 rad/s and stays above its reference for 2.40 s.

## Worked example

The DC machine of the course drive on the full bridge; every value is assumed.

1. Chopper: on the 800 V link the rated 400 V needs $$M$$ = 0.50.
2. Current loop at 502.5 Hz with $$L$$ = 20 mH: $$K_{pi} = 2\pi f_{ci} L$$ = 63.1 Ω. Phase margin: 62.8°.
3. Speed loop at 50.25 Hz with $$J$$ = 0.10 kg m² and $$k$$ = 2.4 N m/A: $$K_{p\omega} = 2\pi f_{c\omega} J/k$$ = 13.2 A s/rad. Phase margin: 73.8°.
4. Start under the limit of 16 A: the reference leaves the limit after 0.665 s; the equation of motion gives 0.656 s.

Loop gains and a simulation of an averaged model, not a measurement: the bridge has no ripple and the speed is measured without delay.

## Try it

```sh
python labs/machines-and-drives/md_dc_drive.py
python labs/machines-and-drives/md_dc_drive.py --speed-crossover 150
python labs/machines-and-drives/md_dc_drive.py --load-step -0.8
```

The script needs only Python; `--traces` prints the curves too.

Predict first: with the speed loop at 150 Hz, what happens to its gain, to the largest deviation after the load step, and to the time the start spends at the limit?

## Check yourself

1. An armature has 0.5 Ω and 5 mH. Which gains put the crossover of its current loop at 1 kHz, with the zero of the PI on the plant pole?
2. A drive has an inertia of 0.02 kg m² and a constant of 0.8 N m/A. Which proportional gain puts the crossover of its speed loop at 80 Hz, and what current does it ask for at a speed error of 0.5 rad/s?
3. Speed controller and inertia alone leave a phase margin of 78°. The closed current loop lags by 9° at the crossover. What is the margin?
4. The drive of question 2 is limited to 20 A and has no load torque. How long does it take from standstill to 300 rad/s?
5. A full bridge on a 600 V link must put a mean of −150 V across an armature that carries +10 A. Which modulation index is needed, and where does the power go?

<details><summary>Answers</summary>

1. $$K_{pi} = 2\pi f_{ci} L$$ = 2π × 1000 Hz × 0.005 H = 31.4 Ω, and $$K_{ii} = 2\pi f_{ci} R$$ = 2π × 1000 Hz × 0.5 Ω = 3142 Ω/s.
2. $$K_{p\omega} = 2\pi f_{c\omega} J/k$$ = 2π × 80 Hz × 0.02 kg m² / 0.8 N m/A = 12.6 A s/rad. At 0.5 rad/s the proportional part asks for 12.6 A s/rad × 0.5 rad/s = 6.3 A.
3. 78° − 9° = 69°.
4. The torque is 0.8 N m/A × 20 A = 16 N m, so $$d\omega/dt$$ = 16 N m / 0.02 kg m² = 800 rad/s². The start takes 300 rad/s / 800 rad/s² = 0.375 s.
5. $$M = v/V_{dc}$$ = −150 V / 600 V = −0.25. The power $$v\,i$$ = −150 V × 10 A = −1500 W is negative: 1.5 kW flows back into the DC link.

</details>

## Where AIPE uses this

The crossovers of this lesson, 502.5 Hz and 50.25 Hz, are those of the course drive. AC drives keep the structure and replace the inner loop by the [dq current loop of the inverter](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md). No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, *Electric Machines and Drives: A First Course*, Wiley, 2012: the chapter on designing feedback controllers for motor drives.
- W. Leonhard, *Control of Electrical Drives*, 3rd edition, Springer, 2001: the chapters on the control of the separately excited DC machine.

This lesson builds on [Cascaded loops, limits and anti-windup](../../power-electronics/modelling-and-control/cascaded-loops-limits-and-anti-windup.md) and [Single-phase half- and full-bridge inverter](../../power-electronics/ac-dc-and-dc-ac/single-phase-inverter-and-pwm.md). Previous: [The mechanical side: load, inertia and four quadrants](mechanical-load-and-four-quadrant-operation.md). Next: [The induction machine: slip and the equivalent circuit](../dc-and-ac-machines/induction-machine-slip-and-equivalent-circuit.md).
