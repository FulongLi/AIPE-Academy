# The DC machine: armature circuit and torque-speed line

> Module: `md.dc-machines` · DC machines, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/machines-and-drives/md_dc_machine.py`

Seen from its brushes, a DC machine is a short circuit with a voltage inside it that grows with the speed. This lesson turns that circuit into one straight line of torque against speed, and shows what moves the line and why the machine is never switched on directly.

## What you will be able to do

- Write the equation of the armature circuit and predict speed, current and torque at a load from the voltage, the resistance and the machine constant.
- Draw the torque-speed line and move it with the armature voltage and with the field.
- Compute the electrical and the mechanical time constant of a start.

## The key picture

![A circuit: a DC source, a resistor and an inductor in the upper line, and the armature of a DC machine, drawn as a circle with two brushes, which closes the loop. An arrow beside the machine shows the back-EMF. A shaft joins the machine to a block for the fan. Text below gives the equation of the circuit](../../../assets/machines-and-drives/dc-and-ac-machines/md05-circuit.svg)

*Figure 1. The armature circuit of the DC machine of the course drive, with the fan on its shaft.*

[Force, torque and back-EMF](../machine-fundamentals/force-torque-and-back-emf.md) showed that the commutator keeps the torque in one direction and that one constant $$k$$ gives both $$T = k\,i$$ and $$e = k\,\omega$$. Between its brushes the armature is then a resistance $$R$$ (Ω) and an inductance $$L$$ (H) in series with the back-EMF:

$$
v = R\,i + L\,\frac{di}{dt} + k\,\omega
$$

The machine is the DC machine of the course drive (`labs/machines-and-drives/drive_design.py`). Its parameters are representative and assumed; they describe no product. Its field has a supply of its own, and the field sets $$k$$.

## In steady state the torque falls in a straight line

![A straight line of torque against speed that falls from its largest value at standstill to zero at the no-load speed, with a dot at each end. A third dot near the lower end, named by a label, marks the rated point, and a dashed line the rated torque](../../../assets/machines-and-drives/dc-and-ac-machines/md05-line.svg)

*Figure 2. The torque-speed line at 400 V and rated field.*

In steady state the current does not change and the inductance drops no voltage: $$v = R\,i + k\,\omega$$. With $$i = T/k$$ this is a straight line of torque against speed:

$$
T = \frac{k}{R}\,(v - k\,\omega)
$$

At the no-load speed $$v/k$$, here 1592 rpm, the back-EMF equals the voltage and no current flows. At standstill there is no back-EMF, and only the resistance limits the current: $$v/R$$ = 267 A, which is 640 N m.

The rated current of 16 A uses the lowest part of the line. From no load to the rated current the speed falls by only 95 rpm, 6 % (10 rad/s): the machine nearly holds its speed under load.

## The load picks the point, the armature voltage moves the line

![Eight steep parallel lines of torque against speed, one for each armature voltage above zero, and the curve of a fan load that rises with the square of the speed. The line of the chosen voltage is drawn thick, and a dot marks where it meets the load; at 0 V the dot lies at the origin, the machine at rest. Lines of text give the voltage, the speed, the current and the torque](../../../assets/machines-and-drives/dc-and-ac-machines/md05-voltage.svg)

*Figure 3. The line at the eight armature voltages above zero, and the fan load; at 0 V the machine stays at rest. On the AIPE website the armature voltage can be changed.*

The load of the course drive is a fan: a friction torque plus a torque that grows with the square of the speed, 80 % of the rated torque at rated speed. The 1.0 N m of friction is the machine's own (bearings and brushes, the friction loss of [Losses, efficiency and ratings](../machine-fundamentals/losses-efficiency-and-ratings-of-machines.md)); it is counted with the load because both oppose the air-gap torque. The machine settles where its air-gap torque equals this load torque, friction included: at 400 V that is 1513 rpm and 13.1 A.

The design holds the iron loss as a power, 150 W at rated speed. This balance leaves it out, since as a torque it would be only 0.96 N m there; with it the point would be 1511 rpm and 13.5 A. The lab takes it off the power at the shaft.

A lower voltage moves the line to the left and does not turn it: the no-load speed is $$v/k$$, and the slope $$k^2/R$$ holds no voltage. At 200 V the point lies at 774 rpm. A drive sets the speed with the armature voltage.

## A weaker field: faster, with less torque for each ampere

![Three lines of torque against speed at the same voltage, for the rated field and two weaker fields. Each weaker field moves the no-load speed to the right and makes the line flatter. A fan load curve crosses all three, and dots mark the crossings](../../../assets/machines-and-drives/dc-and-ac-machines/md05-field.svg)

*Figure 4. The line at 400 V and three fields, on the fan load.*

The constant $$k$$ follows the field. A weaker field raises the no-load speed $$v/k$$ and makes the line flatter, because its slope is $$k^2/R$$. At 80 % of the field the no-load speed is 1989 rpm.

Every newton metre now costs more current. On this fan the machine would run at 1815 rpm and draw 23.3 A, above its rated 16 A. A weaker field is for speeds above the rated speed at loads light enough for the current.

## The start: two time constants that swing together

![Two curves against time after the full voltage is switched on at standstill. The armature current rises steeply to a peak well above the rated current and below the standstill current, then falls to its steady value. The speed rises, passes slightly above its final value and settles](../../../assets/machines-and-drives/dc-and-ac-machines/md05-start.svg)

*Figure 5. Current and speed after 400 V are switched on at standstill; a simulation.*

The machine stores energy in its inductance and in the inertia $$J$$ (kg m²) of rotor and load. Each store gives a time constant:

$$
\tau_e = \frac{L}{R}, \qquad \tau_m = \frac{J\,R}{k^2}
$$

At a fixed speed the current settles with $$\tau_e$$ = 13.3 ms, the transient of [Capacitors, inductors and RC/RL transients](../../foundations/circuits/capacitors-inductors-and-rc-rl-transients.md). $$\tau_m$$ = 26.0 ms is the time the standstill torque would need to bring the inertia to the no-load speed.

At switch-on there is no back-EMF yet, so the current heads for the standstill current. The speed follows almost as fast: when the current peaks at 171 A after 21 ms, 10.7 times the rated current, the back-EMF is already 143 V.

The two stores exchange energy. When $$\tau_m$$ is less than four times $$\tau_e$$, as here with a ratio of 1.95, current and speed swing past their final values: the speed peaks at 1584 rpm, 4.6 % above its final value. Without load torque this is a second-order system with damping $$\tfrac{1}{2}\sqrt{\tau_m/\tau_e}$$ = 0.70, below one.

Commutator, brushes and shaft are not built for that. The armature voltage is therefore raised with the speed, and the drive limits the current to 16 A.

## Worked example

The DC machine of the course drive; every value is assumed.

1. Rated point: at 400 V and 16 A the resistance of 1.5 Ω drops 24 V, so the back-EMF is 376 V.
2. Speed and torque: with $$k$$ = 2.4 V s/rad, $$\omega = e/k$$ is 1496 rpm and $$T = k\,i$$ = 38.4 N m.
3. Ends of the line: $$v/k$$ is 1592 rpm at no load, and $$v/R$$ = 267 A at standstill.
4. On the fan: the line meets the load at 1513 rpm and 13.1 A.
5. Start: $$\tau_e$$ = 13.3 ms and $$\tau_m$$ = 26.0 ms; switched on directly, the current peaks at 171 A.

A calculation and a simulation on a model with constant parameters and an ideal source, not a measurement.

## Try it

```sh
python labs/machines-and-drives/md_dc_machine.py
python labs/machines-and-drives/md_dc_machine.py --voltage 200
python labs/machines-and-drives/md_dc_machine.py --field 0.8
```

The script needs only Python. The values of this lesson are in `rated`, `line`, `point`, `against_voltage`, `against_field` and `start`.

Predict first: at half the armature voltage, what happens to the no-load speed, to the standstill current and to the speed drop between no load and the rated current?

## Check yourself

1. A machine with a constant of 0.5 V s/rad and an armature resistance of 2 Ω is fed with 100 V. What are its no-load speed, its standstill current and its standstill torque?
2. The machine of question 1 drives a load of 5 N m. What are its current, its back-EMF and its speed?
3. The voltage is lowered to 60 V and the load still asks for 5 N m. What is the speed now, and how far is it below the new no-load speed?
4. The field is weakened to 80 % at 100 V and 5 N m. What are the current and the speed?
5. The machine of question 1 has an armature inductance of 10 mH and turns an inertia of 0.02 kg m². What are its two time constants, and what does their ratio say about the current of a direct start?

<details><summary>Answers</summary>

1. No-load speed $$v/k$$ = 100 V / 0.5 V s/rad = 200 rad/s. Standstill current $$v/R$$ = 100 V / 2 Ω = 50 A, and the torque is 0.5 N m/A × 50 A = 25 N m.
2. $$i = T/k$$ = 5 N m / 0.5 N m/A = 10 A. The resistance drops 2 Ω × 10 A = 20 V, so $$e$$ = 80 V and $$\omega = e/k$$ = 160 rad/s.
3. The current is still 10 A and the drop still 20 V, so $$e$$ = 40 V and the speed is 80 rad/s. The no-load speed is 60 V / 0.5 V s/rad = 120 rad/s: the speed lies 40 rad/s below it, as before.
4. $$k$$ = 0.4 V s/rad. The current is 5 N m / 0.4 N m/A = 12.5 A, the drop 25 V, so $$e$$ = 75 V and the speed is 75 V / 0.4 V s/rad = 187.5 rad/s: faster, with more current.
5. $$\tau_e = L/R$$ = 0.01 H / 2 Ω = 5 ms. $$\tau_m = J R/k^2$$ = 0.02 kg m² × 2 Ω / (0.5 V s/rad)² = 160 ms. The speed is far slower than the current, so in a direct start the current nearly reaches the standstill current of 50 A before any back-EMF has built up.

</details>

## Where AIPE uses this

The armature circuit and the fan load of this lesson are the plant of every lesson of this course that drives the DC machine. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. E. Fitzgerald, C. Kingsley and S. D. Umans, *Electric Machinery*, 6th edition, McGraw-Hill, 2003: the chapter on DC machines.
- N. Mohan, *Electric Machines and Drives: A First Course*, Wiley, 2012: the chapter on DC-motor drives.
- MIT 6.685 — Electric Machines (Fall 2013), https://ocw.mit.edu/courses/6-685-electric-machines-fall-2013/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

This lesson builds on [Force, torque and back-EMF: one coil in a field](../machine-fundamentals/force-torque-and-back-emf.md) and [Capacitors, inductors and RC/RL transients](../../foundations/circuits/capacitors-inductors-and-rc-rl-transients.md). Previous: [Windings and the rotating field](../machine-fundamentals/windings-mmf-and-the-rotating-field.md). Next: [The mechanical side: load, inertia and four quadrants](../drives-and-control/mechanical-load-and-four-quadrant-operation.md).
