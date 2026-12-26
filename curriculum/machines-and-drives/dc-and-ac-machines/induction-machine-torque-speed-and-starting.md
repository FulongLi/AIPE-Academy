# The torque-speed curve, starting and the two tests

> Module: `md.induction-machines` · Induction machines, lesson 2 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/machines-and-drives/md_induction_torque.py`

The equivalent circuit of an induction machine holds its whole torque-speed curve: the start, the largest torque, and what happens above synchronous speed. This lesson draws that curve from the circuit and shows how two tests find the circuit.

## What you will be able to do

- Derive the torque-speed curve with a Thévenin equivalent, find the breakdown torque and its slip, and name the regions of the curve: motor, generator, brake.
- Compute the starting current and torque and compare the ways of starting.
- Say how the no-load test and the locked-rotor test give the parameters, as the two tests of the transformer do.

## The key picture

![A curve of torque against speed: it starts at a moderate torque at standstill, rises to a peak at about four fifths of synchronous speed and falls steeply to zero at synchronous speed; dots mark the start, the peak and the rated point](../../../assets/machines-and-drives/dc-and-ac-machines/md09-curve.svg)

*Figure 1. Torque of the induction machine of the course drive against its speed, at 400 V and 50 Hz.*

The machine is the induction machine of the course drive: 7.5 kW, 400 V, 50 Hz, four poles, with a synchronous speed of 1500 rpm. All its parameters are representative and assumed; they describe no product. Torques in this lesson are air-gap torques and currents are RMS.

[The induction machine: slip and the equivalent circuit](induction-machine-slip-and-equivalent-circuit.md) gave the circuit and the slip $$s$$. The machine works on the steep part near synchronous speed; the rest of the curve decides how it starts and how much overload it survives.

## Seen from the rotor: one source, one impedance

![A circuit of one loop: an AC source, a resistor and an inductor inside a dashed outline, then the rotor leakage reactance and a resistor whose value is the rotor resistance divided by the slip](../../../assets/machines-and-drives/dc-and-ac-machines/md09-thevenin.svg)

*Figure 2. Thévenin equivalent of supply, stator and magnetising branch, with the rotor branch connected.*

The torque is the air-gap power, which is the power in $$R_r'/s$$, divided by the synchronous speed $$\omega_s$$. So only the rotor current is needed. Replace everything left of the rotor branch by its Thévenin equivalent ([Node, mesh and equivalent-circuit methods](../../foundations/circuits/circuit-analysis-methods.md)), with $$V_\varphi$$ the phase voltage:

$$
V_\text{th} = V_\varphi\,\frac{jX_m}{R_s + j(X_{ls} + X_m)}, \qquad R_\text{th} + jX_\text{th} = \frac{jX_m\,(R_s + jX_{ls})}{R_s + j(X_{ls} + X_m)}
$$

For the course machine $$\lvert V_\text{th} \rvert$$ = 222.7 V, $$R_\text{th}$$ = 0.56 Ω and $$X_\text{th}$$ = 1.22 Ω. One loop is left, and the torque follows:

$$
T = \frac{3\,\lvert V_\text{th} \rvert^2\,R_r'/s}{\omega_s\left[(R_\text{th} + R_r'/s)^2 + (X_\text{th} + X_{lr}')^2\right]}
$$

## Breakdown: the torque stays, its slip moves

![Lines of text with the rotor resistance, the slip at breakdown, the starting torque and the starting current, above a torque-speed curve whose peak touches a dashed level line; a dashed curve shows the machine with the rotor resistance of the design](../../../assets/machines-and-drives/dc-and-ac-machines/md09-rotor-resistance.svg)

*Figure 3. The torque-speed curve for one rotor resistance, here the 0.50 Ω of the design. On the AIPE website the rotor resistance can be changed.*

The power in $$R_r'/s$$ is largest when that resistance equals the magnitude of the impedance in front of it. That gives the slip at breakdown and the breakdown torque:

$$
s_\text{max} = \frac{R_r'}{\sqrt{R_\text{th}^2 + (X_\text{th} + X_{lr}')^2}}, \qquad T_\text{max} = \frac{3\,\lvert V_\text{th} \rvert^2}{2\,\omega_s\left[R_\text{th} + \sqrt{R_\text{th}^2 + (X_\text{th} + X_{lr}')^2}\right]}
$$

The breakdown torque holds no $$R_r'$$; its slip is proportional to $$R_r'$$. The course machine reaches 153 N m at a slip of 19.7 %, which is 1205 rpm. With 1.00 Ω in the rotor the peak is the same and lies at 39.4 %.

## Brake, motor, generator

![A torque-speed curve over three regions: left of standstill the torque stays positive, between standstill and synchronous speed lies the motor curve with its peak, right of synchronous speed the torque is negative with a deeper peak](../../../assets/machines-and-drives/dc-and-ac-machines/md09-regions.svg)

*Figure 4. The same curve from a slip of 2 to a slip of −1.*

The formula holds for every slip. From standstill to synchronous speed the machine is a motor. Driven above synchronous speed the slip is negative, $$R_r'/s$$ is negative and so is the torque: the machine is a generator, with a breakdown of −239 N m at 1795 rpm.

Turned against the field, the slip is above 1. The torque still acts with the field, so it brakes the rotor. At a slip of 2 the course machine brakes with 34.8 N m and draws 88.7 A.

## Starting: much current, little torque

![Two curves of stator current against speed, one at full and one at reduced voltage: each stays near its starting value over most of the speed range and falls steeply near synchronous speed, where it crosses a dashed line at the rated current](../../../assets/machines-and-drives/dc-and-ac-machines/md09-starting.svg)

*Figure 5. Stator current during a start at 400 V and at 231 V.*

At standstill the slip is 1 and only the small $$R_r'$$ limits the rotor current. Connected directly, the course machine draws 85.8 A for 65.2 N m. The circuit is linear, so a lower voltage lowers the current in proportion and the torque with the square.

- **Star-delta:** a machine built for delta starts in star, with $$1/\sqrt{3}$$ of the voltage on each winding. Torque and line current both fall to a third. The course machine is star-connected; at 231 V it gives 21.7 N m.
- **Soft starter:** it raises the voltage gradually, with the same trade of torque for current.
- **Rotor resistance:** resistors in a wound rotor raise the starting torque and lower the current (Figure 3): 110.5 N m at 79.0 A with 1.00 Ω.
- **Inverter:** it starts at a low frequency, so the slip stays small and the starting current never flows.

## Two tests give the parameters

![The equivalent circuit drawn twice: above, in the no-load test, the rotor branch is dashed; below, in the locked-rotor test, the core-loss resistance and the magnetising reactance are dashed; under each circuit stand the meter readings and what they give](../../../assets/machines-and-drives/dc-and-ac-machines/md09-tests.svg)

*Figure 6. The no-load test and the locked-rotor test on the circuit of the course machine.*

The tests mirror the open-circuit and short-circuit tests of [The power transformer: tests, losses and regulation](../machine-fundamentals/transformer-tests-losses-and-regulation.md). At no load the slip is almost zero and the rotor branch is nearly open: the meters see $$X_{ls} + X_m$$. With the rotor locked, a reduced voltage drives the rated current: the meters see the series branch. From the voltage $$V$$, current $$I$$ and power $$P$$ of each test (subscript $$k$$ locked, 0 no load), and $$R_s$$ measured with direct current:

$$
R_r' \approx \frac{P_k}{3 I_k^2} - R_s, \qquad X_{ls} + X_{lr}' \approx \sqrt{\frac{V_k^2}{3 I_k^2} - \left(\frac{P_k}{3 I_k^2}\right)^2}, \qquad X_m \approx \sqrt{\frac{V_0^2}{3 I_0^2} - \left(\frac{P_0}{3 I_0^2}\right)^2} - X_{ls}
$$

The method splits the leakage reactance equally between stator and rotor; that is an assumption, not a result. On the course machine the readings are 400 V, 6.57 A, 313 W and 66.6 V, 14.29 A, 655 W. They give 33.8 Ω for the design's 33.9 Ω, 1.23 Ω for 1.26 Ω, and 0.47 Ω for 0.50 Ω: the rotor resistance comes out 6 % low, because part of the locked-rotor current flows through $$X_m$$.

## Worked example

The induction machine of the course drive; every value is assumed.

1. Thévenin equivalent at 400 V: $$\lvert V_\text{th} \rvert$$ = 222.7 V, and $$\sqrt{R_\text{th}^2 + (X_\text{th} + X_{lr}')^2}$$ = 2.54 Ω.
2. Breakdown: the slip is 0.50 Ω / 2.54 Ω = 19.7 %, and the torque is 153 N m.
3. Direct start, $$s$$ = 1: 85.8 A, six times the rated 14.29 A, for 65.2 N m.
4. Start at 231 V: 49.5 A, and a third of the torque, 21.7 N m.
5. Locked-rotor test: the readings give a rotor resistance of 0.47 Ω.

A calculation on a linear circuit with assumed parameters, not a measurement: in a real machine saturation and uneven current in the rotor bars change the start.

## Try it

```sh
python labs/machines-and-drives/md_induction_torque.py
python labs/machines-and-drives/md_induction_torque.py --rotor-resistance 1
python labs/machines-and-drives/md_induction_torque.py --voltage 200
```

The script needs only Python. The values of this lesson are in `thevenin`, `breakdown`, `starting`, `regions` and `recovered`.

Predict first: with twice the rotor resistance, what happens to the breakdown torque, to its slip, to the starting torque and to the starting current?

## Check yourself

1. A machine has its breakdown at a slip of 20 % with a rotor resistance of 0.4 Ω. Which rotor resistance puts the breakdown torque at standstill, and how much must be added?
2. A motor built for delta draws 120 A from the line and gives 80 N m on a direct start. What does a star-delta start give? And a soft starter that halves the voltage?
3. A locked-rotor test reads 50 V line-to-line, 10 A and 300 W; the stator resistance is 0.5 Ω. Find the rotor resistance and the leakage reactance of each side.
4. A four-pole machine on 50 Hz is driven at 1560 rpm. What is its slip and in which region does it work? And at 300 rpm against the field?
5. The breakdown torque of a machine is 160 N m. What is it at half the voltage and the same frequency, and where does its slip go?

<details><summary>Answers</summary>

1. The slip at breakdown is proportional to the rotor resistance: 0.4 Ω / 0.2 = 2.0 Ω for a slip of 1. So 1.6 Ω must be added.
2. Star-delta: a third of both, 40 A and 26.7 N m. Soft starter: the current follows the voltage, 60 A, and the torque its square, 20 N m.
3. $$P/(3I^2)$$ = 300 W / 300 A² = 1.0 Ω, so $$R_r'$$ = 1.0 Ω − 0.5 Ω = 0.5 Ω. The impedance is 50 V / ($$\sqrt{3}$$ × 10 A) = 2.89 Ω, the reactance $$\sqrt{2.89^2 - 1.0^2}$$ Ω = 2.71 Ω, and each side has 1.35 Ω.
4. Synchronous speed is 1500 rpm. At 1560 rpm the slip is −4.0 %: a generator. Against the field the speed is −300 rpm and the slip (1500 + 300) / 1500 = 1.2: a brake.
5. $$V_\text{th}$$ follows the voltage and the torque its square: 40 N m. The slip at breakdown holds no voltage and stays where it is.

</details>

## Where AIPE uses this

The breakdown torque limits the overload of a drive, and the starting current is what an inverter avoids by starting at a low frequency ([From DC to three-phase AC: the two-level bridge](../../power-electronics/ac-dc-and-dc-ac/two-level-inverter-switching-states.md)). The parameters the two tests give are the ones a control scheme of the machine is tuned with. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. E. Fitzgerald, C. Kingsley and S. D. Umans, *Electric Machinery*, 6th edition, McGraw-Hill, 2003: the chapter on polyphase induction machines.
- S. J. Chapman, *Electric Machinery Fundamentals*, 5th edition, McGraw-Hill, 2012: the chapter on induction motors.

This lesson builds on [The induction machine: slip and the equivalent circuit](induction-machine-slip-and-equivalent-circuit.md) and [Node, mesh and equivalent-circuit methods](../../foundations/circuits/circuit-analysis-methods.md). Previous: [The induction machine: slip and the equivalent circuit](induction-machine-slip-and-equivalent-circuit.md).
