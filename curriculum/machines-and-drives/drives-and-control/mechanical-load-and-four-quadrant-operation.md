# The mechanical side: load, inertia and four quadrants

> Module: `md.drive-systems` · Drive systems, lesson 1 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/machines-and-drives/md_load_quadrants.py`

A machine makes torque, and a load asks for torque. This lesson looks at the shaft between them: how fast a drive changes its speed, where it settles, and where the energy goes when it brakes.

## What you will be able to do

- Write the equation of motion of a drive and find the time it takes to change its speed.
- Find the operating point where the torque curves of machine and load meet, and say whether it is stable.
- Name the four quadrants with the direction of power in each, say where braking energy goes, and refer an inertia and a torque through a gear.

## The key picture

![A diagram from left to right: a block for the drive, joined by two wires to the armature of a DC machine, and a shaft drawn as a double line from the machine to a block for the fan load](../../../assets/machines-and-drives/drives-and-control/md06-drive.svg)

*Figure 1. The course drive seen from its shaft: the machine gives the torque $$T$$, the load asks for the torque $$T_\mathrm{L}$$, and the shaft carries the moment of inertia $$J$$.*

The machine is the DC machine of the course drive with its fan load (`labs/machines-and-drives/drive_design.py`). All parameters are representative and assumed; they describe no product. Here the machine is only a source of torque, $$T = k\,i$$: the drive holds the armature current $$i$$ (A) at up to 16 A.

## Torque that is left over accelerates

![Three lines of text with the torque at the current limit, the speed the drive settles at and the time to the rated speed. Below, a plot of speed against time during a start: the speed rises steeply, bends over and reaches the dashed line of the rated speed, where a dot marks the time](../../../assets/machines-and-drives/drives-and-control/md06-start.svg)

*Figure 2. A start from standstill with a current limit of 16 A. On the AIPE website the current limit can be changed.*

The moment of inertia $$J$$ (kg m²) resists a change of the angular speed $$\omega$$ (rad/s). Only the torque that the load leaves over accelerates the shaft:

$$
J\,\frac{d\omega}{dt} = T - T_\mathrm{L}(\omega)
$$

With a constant difference, a change of speed $$\Delta\omega$$ takes $$\Delta t = J\,\Delta\omega / (T - T_\mathrm{L})$$. Here the load torque grows with the speed, so the lab steps the equation.

At the rated speed the load asks for 30.72 N m, which needs 12.8 A. A drive limited to less never gets there: at 10 A it settles at 1316 rpm.

## Three shapes of load torque

![Three curves of load torque over the speed that end in the same point: a level line, a straight line from zero, and the fan load, which starts at its friction torque and rises with the square of the speed](../../../assets/machines-and-drives/drives-and-control/md06-loads.svg)

*Figure 3. Three curves of load torque: constant, in proportion to the speed, and the fan load of the course drive, a square law on top of its friction.*

A hoist, or dry friction, asks for the same torque at every speed. Viscous friction asks for a torque in proportion to the speed, and a fan or a pump for one that grows with its square.

The load of the course drive combines two of them: 1.0 N m of friction and a square law, together 30.72 N m at the rated speed. The friction is the machine's own, in bearings and brushes; it is counted with the load here because both oppose the air-gap torque $$T$$, and the iron loss is not counted as a load.

## Where the two curves meet

![Two curves of torque over speed: the fan load rises with the square of the speed and the line of the machine falls steeply; a dot marks where they cross](../../../assets/machines-and-drives/drives-and-control/md06-point.svg)

*Figure 4. The fan load and the torque-speed line of the machine at 400 V.*

A steady speed needs $$T = T_\mathrm{L}$$: the operating point is where the two curves cross. With the full 400 V and no limit the machine follows its torque-speed line and meets the load at 1513 rpm and 31.4 N m.

The point is stable if a slightly higher speed makes the load ask for more than the machine gives:

$$
\frac{dT_\mathrm{L}}{d\omega} > \frac{dT}{d\omega}
$$

Here the load gains 0.38 N m for each rad/s and the machine loses 3.84 N m, so the point is stable.

## Four quadrants

![A plane with the speed on the horizontal axis and the torque on the vertical axis. The upper right and lower left quadrants are marked motoring, with power from the supply to the load; the lower right and upper left are marked braking, with power from the load to the supply](../../../assets/machines-and-drives/drives-and-control/md06-quadrants.svg)

*Figure 5. The four quadrants of torque and speed, and the direction of the power in each.*

The mechanical power is $$P = T\,\omega$$. Where torque and speed have the same sign it is positive: the machine is a motor, forwards or backwards. Where the signs differ it is negative: the machine brakes and works as a generator, except below 10 rad/s at 16 A, where the back-EMF is smaller than the resistive drop and the supply still feeds power in.

At rated torque and speed 6.02 kW cross the air gap, in either direction.

## Braking takes the kinetic energy out

![Two areas stacked over the time of a stop: the power the machine takes, which falls in proportion to the speed, and above it the power that the fan and the friction take, which falls faster](../../../assets/machines-and-drives/drives-and-control/md06-stop.svg)

*Figure 6. The power taken out of the rotating masses during a stop by braking; the areas are energies. The lower area enters the machine through the air gap.*

A turning shaft stores the kinetic energy $$W = \tfrac{1}{2} J\,\omega^2$$, and a stop has to take all of it out. The load takes a part; the rest, 0.89 kJ in a stop at 16 A, enters the machine through the air gap as mechanical energy. There the armature resistance turns part of it into heat, and 0.77 kJ reach the terminals.

That energy must go somewhere: back into a supply that accepts it, into the capacitor of the DC link, whose voltage rises, or into a braking resistor as heat. The course drive specifies neither, so the lab computes only how much arrives.

Without a braking torque, fan and friction need 4.0 s to stop the drive. That is an upper figure: with the field on, the iron loss, left out here, brakes with a further 0.96 N m at the rated speed.

## A gear trades speed for torque

![Two circles that touch, a small wheel on the motor shaft and a larger wheel on the load shaft, turning in opposite senses, with the speed, the torque and the inertia of the load referred to the motor shaft](../../../assets/machines-and-drives/drives-and-control/md06-gear.svg)

*Figure 7. A gear of ratio $$n$$ = 3 as two pitch circles.*

A gear of ratio $$n$$ lets the motor turn $$n$$ times as fast as the load. Without loss the power and the kinetic energy are the same on both sides, so a load torque $$T_\mathrm{L}$$ and a load inertia $$J_\mathrm{L}$$ appear at the motor shaft as

$$
T' = \frac{T_\mathrm{L}}{n}, \qquad J' = \frac{J_\mathrm{L}}{n^2}
$$

The motor's own inertia $$J_\mathrm{M}$$ is added to $$J'$$, and the single pair of wheels drawn reverses the sense of rotation. The course drive names a ratio of 3 for a gear; its fan sits on the motor shaft.

## Worked example

The DC machine of the course drive with its fan; every value is assumed.

1. Torque at the limit: $$T = k\,i$$ = 2.4 N m/A × 16 A = 38.4 N m.
2. At the rated speed, 1496 rpm or 156.7 rad/s, fan and friction ask for 30.72 N m, 80 % of it. That leaves 7.68 N m to accelerate with.
3. Without any load, $$J$$ = 0.10 kg m² would reach that speed in $$J\,\omega / T$$ = 0.41 s. With the load, stepping the equation gives 0.67 s.
4. Kinetic energy at the rated speed: $$\tfrac{1}{2} J\,\omega^2$$ = 1.23 kJ.
5. Braking with −38.4 N m stops the drive in 0.33 s, because the load torque helps.
6. Of that energy 0.89 kJ enter the machine through the air gap, and 0.77 kJ reach the terminals; fan, friction and the armature resistance take the rest.

A calculation on a model with assumed parameters, not a measurement: the current is at its limit at once, and the supply accepts what reaches the terminals.

## Try it

```sh
python labs/machines-and-drives/md_load_quadrants.py
python labs/machines-and-drives/md_load_quadrants.py --limit 13
python labs/machines-and-drives/md_load_quadrants.py --inertia 0.2
```

Predict first: with `--limit 13` the machine gives 13/16 of the torque. Will the start take about a quarter longer, or more than twice as long?

## Check yourself

1. A drive has a moment of inertia of 0.5 kg m². Its machine gives 20 N m and the load asks for a constant 8 N m. How long does it take from standstill to 120 rad/s?
2. At the crossing of two torque curves the torque of the machine rises by 0.2 N m for each rad/s and the load torque rises by 0.5 N m. Is the point stable? What if the load torque were constant?
3. A machine turns at −100 rad/s and gives a torque of +15 N m. What is the name of this quadrant, how large is the power, and where does it flow?
4. A rotor with 2 kg m² turns at 150 rad/s. How much energy must a stop take out, and what is the mean power if the stop lasts 3 s?
5. A load with an inertia of 2.0 kg m² asks for 40 N m. It sits behind a gear of ratio 5 on a motor whose own inertia is 0.02 kg m². What inertia and what load torque does the motor see?

<details><summary>Answers</summary>

1. The torque left over is 20 N m − 8 N m = 12 N m. $$\Delta t$$ = 0.5 kg m² × 120 rad/s / 12 N m = 5.0 s.
2. Stable: the load torque rises faster than the torque of the machine, 0.5 N m against 0.2 N m for each rad/s, so a speed that is too high is pulled back. With a constant load torque its slope is zero, which is less than 0.2 N m for each rad/s: the point is unstable and the speed runs away.
3. Speed and torque have opposite signs, so the machine brakes; the speed is negative, so it is braking backwards. $$P$$ = 15 N m × (−100 rad/s) = −1500 W: 1500 W flow from the load into the machine through the air gap.
4. $$W$$ = ½ × 2 kg m² × (150 rad/s)² = 22500 J = 22.5 kJ. Over 3 s that is a mean power of 7.5 kW.
5. The load inertia counts 2.0 kg m² / 5² = 0.08 kg m² at the motor shaft; with the motor's own 0.02 kg m² the motor accelerates 0.10 kg m². The load torque counts 40 N m / 5 = 8 N m.

</details>

## Where AIPE uses this

[The DC drive: a current loop inside a speed loop](dc-drive-with-cascaded-control.md) builds the loops that hold the current at its limit and the speed at its reference. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, *Electric Machines and Drives: A First Course*, Wiley, 2012: the chapter on the requirements of the mechanical system of a drive.
- W. Leonhard, *Control of Electrical Drives*, 3rd edition, Springer, 2001: the opening chapters on the mechanics and the dynamics of a drive.

This lesson builds on [The DC machine: armature circuit and torque-speed line](../dc-and-ac-machines/dc-machine-model-and-torque-speed-curve.md) and [Rates, areas and first-order equations](../../foundations/mathematics/rates-areas-and-first-order-equations.md). Previous: [The DC machine: armature circuit and torque-speed line](../dc-and-ac-machines/dc-machine-model-and-torque-speed-curve.md). Next: [The DC drive: a current loop inside a speed loop](dc-drive-with-cascaded-control.md).
