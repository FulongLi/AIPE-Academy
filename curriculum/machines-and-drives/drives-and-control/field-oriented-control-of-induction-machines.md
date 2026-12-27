# Field-oriented control of the induction machine

> Module: `md.foc` · Field-oriented control, lesson 3 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/machines-and-drives/md_foc_induction.py`

An induction machine has no magnet that shows where its flux is, so the controller has to compute it. This lesson lays the stator current on the rotor flux, finds the slip that keeps it there, and shows what a wrong rotor time constant does.

## What you will be able to do

- Explain why the controller must compute where the rotor flux is, and how it does so from the two current references and the rotor angle.
- Compute the flux current, the torque current and the slip frequency that keeps the orientation.
- Show what a wrong rotor time constant does to flux and torque, and compare field orientation with volts-per-hertz control and direct with indirect orientation.

## The key picture

![A plane of current with equal scales. A violet arrow to the right is the axis of the rotor flux. A blue arrow from the origin, the current of the stator winding, points steeply upwards; a green line along the flux axis and an orange upright line are its two parts](../../../assets/machines-and-drives/drives-and-control/md16-axes.svg)

*Figure 1. The current of the stator winding of the course machine at its rated point, seen from the rotor flux.*

The machine is the induction machine of the course drive (`labs/machines-and-drives/drive_design.py`): 7.5 kW, 400 V, 50 Hz. All its parameters are representative and assumed; they describe no product.

The d axis lies on the rotor flux linkage $$\psi_r$$, the q axis a right angle ahead of it. The current of the stator winding then has a part $$i_d$$ along the flux, the flux current, and a part $$i_q$$ across it, the torque current; $$i_d$$ differs slightly from the current of the magnetising branch of the equivalent circuit, which builds the air-gap flux. Currents and flux linkage here are peak values; torques are air-gap torques.

## The flux has to be computed

![A sawtooth against time: the angle by which the rotor flux is ahead of the rotor rises in a straight line to a full turn, starts again at zero and repeats](../../../assets/machines-and-drives/drives-and-control/md16-slip-angle.svg)

*Figure 2. The angle by which the rotor flux is ahead of the rotor of the course machine, at the rated point.*

In the permanent-magnet machine the magnet sits on the rotor, so the position sensor gives the d axis. Here the rotor flux is induced. It turns at the stator frequency, 50 Hz, while the rotor turns at 48.58 Hz in electrical terms ([The induction machine: slip and the equivalent circuit](../dc-and-ac-machines/induction-machine-slip-and-equivalent-circuit.md)).

The difference is the slip frequency, 1.42 Hz: the flux gains a whole electrical turn on the rotor every 0.70 s. A sensor on the shaft cannot see that turn, so the controller must add it.

## Two currents, two jobs

![A plot of torque against the torque current: a thick straight line through the origin passes the marked rated point, and a dashed line of half the slope lies below it](../../../assets/machines-and-drives/drives-and-control/md16-torque-line.svg)

*Figure 3. Air-gap torque of the course machine against the torque current, with the flux current held.*

In steady state, with the magnetising inductance $$L_m$$, the rotor inductance $$L_r = L_m + L_{lr}'$$ and $$p$$ pole pairs:

$$
\psi_r = L_m\,i_d, \qquad T = \tfrac{3}{2}\,p\,\frac{L_m}{L_r}\,\psi_r\,i_q
$$

The flux current alone sets the flux. With the flux held, the torque is proportional to the torque current, here 2.78 N m/A, as in a DC machine.

The rotor carries the current that balances it only if the flux passes the rotor at the slip angular frequency $$\omega_\text{sl}$$, electrical, which the rotor time constant $$\tau_r$$ sets:

$$
\omega_\text{sl} = \frac{i_q}{\tau_r\,i_d}, \qquad \tau_r = \frac{L_r}{R_r'}
$$

## Indirect orientation: the slip added to the rotor angle

![Two block diagrams. Above, on two lines: the flux reference gives the flux current reference and the speed controller gives the torque current reference; both enter the current control, which is followed by the inverter and the machine, and the speed returns to the speed controller. Below, on one line: the same two references enter a highlighted slip calculator, an integrator follows, and a summing junction adds the rotor angle from above to give the flux angle](../../../assets/machines-and-drives/drives-and-control/md16-loop.svg)

*Figure 4. The drive of the induction machine with indirect field orientation. Above: the two current references on their way to the current control. Below: the flux angle, computed from the same two references and the rotor angle.*

The speed loop and the two current loops are those of the permanent-magnet drive; the current loops see the transient inductance of the stator. Three things differ. The flux reference sets $$i_d^*$$, a slip calculator turns the two current references into a slip frequency, and its integral is added to the measured rotor angle $$\theta_r$$:

$$
\theta = \theta_r + \int \omega_\text{sl}^*\,dt, \qquad \omega_\text{sl}^* = \frac{i_q^*}{\tau_r^*\,i_d^*}
$$

The sum $$\theta$$ is the angle of the transform ([The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md)). This is indirect orientation: it needs a position sensor and $$\tau_r^*$$, the rotor time constant the controller believes, and works at standstill.

Direct orientation estimates the flux from measured voltages and currents, or measures it, and uses its angle. It needs no slip relation, but an estimate that integrates the voltage is poor at low speed.

## The flux slowly, the torque at once

![Two plots against time. Above, the rotor flux rises along an exponential towards its rated value. Below, a thick line stays at zero, jumps almost to the rated torque at a marked instant and creeps on; a dashed line rises slowly from time zero](../../../assets/machines-and-drives/drives-and-control/md16-build-up.svg)

*Figure 5. Rotor flux and air-gap torque of the course machine after a step of the flux current.*

The flux follows the flux current only with the rotor time constant:

$$
\tau_r\,\frac{d\psi_r}{dt} + \psi_r = L_m\,i_d
$$

With $$\tau_r$$ = 0.224 s it takes 0.67 s to reach 95 %. So the drive builds the flux first and then holds it. The torque then follows $$i_q$$ as fast as the current loop, 0.95 ms to 95 % if that loop is taken as a first-order lag at its crossover frequency.

Volts-per-hertz control reaches the same steady point: field orientation changes nothing in steady state. But it runs open loop. The speed falls by the slip under load, and a change of load is answered slowly and with oscillation, because nothing holds the flux.

## A wrong rotor time constant

![A plane of current with a dashed arrow, the current as the controller believes it to lie, and a blue arrow on it, the true current, with its two parts in green and orange. Beside it lines of text and two bars, torque and rotor flux as shares of their references, both full to a mark](../../../assets/machines-and-drives/drives-and-control/md16-detuning.svg)

*Figure 6. The true current, flux and torque of the course machine when the controller knows the rotor time constant, 100 % of the true value. On the AIPE website the rotor time constant in the controller can be changed.*

The rotor resistance changes with temperature, so $$\tau_r^*$$ is seldom exact. The inverter impresses the current: the controller sets its magnitude and the slip frequency, and the machine divides the current its own way.

A controller that believes 150 % of the true value commands too little slip. More of the current magnetises: the model gives 134.2 % of the flux and 120.0 % of the torque. One that believes 50 % gets 54.2 % of the flux and 58.8 % of the torque.

The model has no saturation. Real iron would not follow a flux far above its rated value, so the figures above 100 % are a limit of the model and no gain.

## Worked example

The course machine at its rated point; every value is assumed.

1. Rotor time constant: $$L_r$$ = 112 mH over $$R_r'$$ = 0.50 Ω gives $$\tau_r$$ = 0.224 s.
2. Winding current: 14.09 A RMS, 19.93 A peak. The current of the core-loss resistance, across the terminals, is no part of it.
3. Resolved on the rotor flux: $$i_d$$ = 8.91 A and $$i_q$$ = 17.82 A.
4. Flux: $$L_m\,i_d$$ with $$L_m$$ = 108 mH is 0.963 Wb.
5. Torque: the formula gives 49.6 N m, the air-gap torque of the circuit.
6. Slip: $$i_q/(\tau_r\,i_d)$$ = 8.93 rad/s, 1.42 Hz. That is the slip of the circuit, 2.84 % of 50 Hz.

A calculation with assumed, constant parameters and no saturation, not a measurement; the lab carries more digits than are printed.

## Try it

```sh
python labs/machines-and-drives/md_foc_induction.py
python labs/machines-and-drives/md_foc_induction.py --time-constant-ratio 1.5
```

The script needs only Python; `rated`, `dynamics`, `detuned` and `against_ratio` hold the values of this lesson.

Predict first: the controller believes 150 % of the true rotor time constant. Is the slip it commands too large or too small, and does the model give more or less flux than asked?

## Check yourself

1. An assumed machine has $$L_m$$ = 80 mH, $$L_{lr}'$$ = 5 mH and $$R_r'$$ = 0.34 Ω. What is its rotor time constant?
2. That machine runs with $$i_d$$ = 6 A and $$i_q$$ = 12 A, peak. Which slip frequency keeps the orientation?
3. The flux current of that machine is stepped from zero. After which time has the flux reached 95 % of its final value?
4. The rotor of that machine warms up and its resistance rises by 25 %; the controller keeps its old value. Does it command too much or too little slip, and what do flux and torque become in a model without saturation?
5. Which of the two methods, direct or indirect orientation, needs the rotor time constant to find the angle, and which is the weaker at very low speed?

<details><summary>Answers</summary>

1. $$L_r$$ = 80 mH + 5 mH = 85 mH, and $$\tau_r$$ = 85 mH / 0.34 Ω = 0.25 s.
2. $$\omega_\text{sl}$$ = 12 A / (0.25 s × 6 A) = 8.0 rad/s, which is 1.27 Hz.
3. A first-order lag reaches 95 % after 3.0 time constants: 0.75 s.
4. The true time constant falls to 0.20 s: the controller believes 125 % of it and still commands 8.0 rad/s where 10.0 rad/s is now right, too little slip. The 13.42 A then divide into 7.11 A along the flux and 11.38 A across it: 118.5 % of the flux, 112.4 % of the torque.
5. Indirect orientation needs it, in the slip calculator. Direct orientation with a flux estimate from the voltage is the weaker at very low speed.

</details>

## Where AIPE uses this

This lesson closes the course: the cascade of [The DC drive: a current loop inside a speed loop](dc-drive-with-cascaded-control.md) now drives an induction machine, with a torque as fast as that of the DC machine. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- W. Leonhard, *Control of Electrical Drives*, 3rd edition, Springer, 2001: the chapters on the control of induction motor drives.
- N. Mohan, *Advanced Electric Drives: Analysis, Control, and Modeling Using MATLAB/Simulink*, Wiley, 2014: the chapters on vector control of induction-motor drives.

This lesson builds on the field-oriented control of the permanent-magnet machine and on volts-per-hertz control. Previous: [More torque per ampere, more speed per volt: MTPA and field weakening](mtpa-and-field-weakening.md).
