# Force, torque and back-EMF: one coil in a field

> Module: `md.electromechanics` · Electromechanical energy conversion, lesson 1 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/machines-and-drives/md_force_torque.py`

Every electric machine does two things at once: it pushes a current that crosses a magnetic field, and it induces a voltage in a conductor that moves through the field. This lesson shows on one coil that the two are one property seen from two sides, which is why the same machine can be a motor and a generator.

## What you will be able to do

- Compute the force on a conductor, the torque of a coil and the voltage induced in it, and show that the torque constant and the back-EMF constant are one number.
- Tell a motor from a generator by the direction of the power.
- Compute the torque of an inductance that changes with angle.

## The key picture

![A circuit: a DC source feeds the armature of a DC machine, drawn as a circle with two brushes; a shaft joins the machine to a block for the load. Two lines of text give the power on the electrical side, back-EMF times current, and on the mechanical side, torque times angular speed; both are the same](../../../assets/machines-and-drives/machine-fundamentals/md01-machine.svg)

*Figure 1. The DC machine of the course drive: 2.4 N m for every ampere and 2.4 V for every radian per second.*

The machine is the DC machine of the course drive, the design every lesson of this course computes with (`labs/machines-and-drives/drive_design.py`). All its parameters are representative and assumed; they describe no product.

## A current in a field is pushed sideways

![A sketch seen along the shaft: a north pole at the left and a south pole at the right, a round rotor between them, and one coil across the rotor at an angle to the field. The side with current towards the viewer is pushed up, the side with current away is pushed down](../../../assets/machines-and-drives/machine-fundamentals/md01-force.svg)

*Figure 2. One coil between two poles, seen along the shaft.*

A conductor of length $$l$$ (m) that carries a current $$i$$ (A) across a field of flux density $$B$$ (T) feels the force $$B\,i\,l$$ (N), at right angles to both. One side of a coil of $$N$$ turns is $$N$$ such conductors, so the force on it is $$F = N B\,i\,l$$. The two sides carry opposite currents, so their forces form a pair that turns the coil.

With the coil on a rotor of radius $$r$$ (m), and the plane of the coil at the angle $$\theta$$ from the field, the torque $$T$$ (N m) is

$$
T = 2\,N B\,l\,r\,\cos\theta \cdot i
$$

$$
{} = K\cos\theta \cdot i
$$

$$K = 2NBlr$$ is the largest flux linkage of the coil, in Wb: turns times flux density times the area $$2rl$$ of the coil.

## A coil that turns has a voltage induced in it

![Two curves over one turn: the flux linkage of the coil is a sine, zero where the plane of the coil lies along the field; its slope is a cosine, largest where the flux linkage is zero](../../../assets/machines-and-drives/machine-fundamentals/md01-linkage.svg)

*Figure 3. Flux linkage of the coil and its slope against the angle.*

The flux linkage of the coil is $$\lambda = K\sin\theta$$. When it turns at the angular speed $$\omega$$ (rad/s), Faraday's law gives the voltage $$e$$ (V) between its ends:

$$
e = \frac{d\lambda}{dt} = K\cos\theta \cdot \omega
$$

The factor $$K\cos\theta$$ is the one of the torque. Torque per ampere, in N m/A, and voltage per unit of speed, in V s/rad, are the same number, and so $$e\,i = T\,\omega$$ at every angle. In a motor $$e$$ opposes the voltage that drives the current, which is why it is called the back-EMF.

## The commutator keeps the torque in one direction

![A sketch of the coil between two poles with the forces on its sides, lines of text with the torque and the voltage at this angle, and a plot over one turn: the constant of the coil alone is a cosine that is negative for half the turn; with a commutator the negative half is folded upwards](../../../assets/machines-and-drives/machine-fundamentals/md01-angle.svg)

*Figure 4. One coil against its angle, at 16 A and 156.7 rad/s. On the AIPE website the angle can be changed.*

Alone, the coil pushes forwards for half a turn and backwards for the other half. A commutator is a ring of segments on the shaft with fixed brushes sliding on it: it reverses the connection of the coil whenever $$\cos\theta$$ changes sign. The torque keeps its direction, and the brushes see a voltage of one polarity.

One coil still pulsates: its constant peaks at 3.77 N m/A, and its mean over a turn is 2.4 N m/A. A real armature has many coils spread round the rotor. With 16 of them the sum varies by only 0.5 % of its mean, and one constant $$k$$ describes the machine:

$$
T = k\,i, \qquad e = k\,\omega
$$

## Motor or generator: follow the power

![A straight line through the origin: the power that crosses the air gap against the armature current at a fixed speed. Positive current gives positive torque and power to the shaft, a motor; negative current gives negative torque and power from the shaft, a generator](../../../assets/machines-and-drives/machine-fundamentals/md01-power.svg)

*Figure 5. Power across the air gap against the armature current, at a fixed speed.*

Count the current into the terminal that the back-EMF makes positive. Then $$e\,i$$ is the power that leaves the electrical side, and it arrives at the shaft as $$T\,\omega$$. Where it is positive the machine is a motor.

Reverse the current at the same speed and the torque reverses with it. It now opposes the rotation, and the power flows from the shaft to the terminals: a generator. Nothing in the machine is changed over.

## Torque without a magnet: reluctance

![Two curves over half a turn of a rotor that is longer in one direction: the inductance of the coil is largest when the long axis lies along the axis of the coil and smallest a quarter turn later; the torque is zero in both positions and largest halfway between them](../../../assets/machines-and-drives/machine-fundamentals/md01-reluctance.svg)

*Figure 6. A coil whose inductance depends on the angle of the rotor.*

A coil also turns a piece of iron that carries no current and no magnet. If the rotor is longer in one direction than in the other, the inductance $$L$$ (H) of the coil depends on the angle $$\theta$$ of the rotor's long axis from the axis of the coil. The coil stores the energy $$\tfrac12 L\,i^2$$, and at a constant current a rotor that can raise the inductance is pulled that way, with the torque

$$
T = \tfrac12\, i^2\,\frac{dL}{d\theta}
$$

It pulls the rotor towards the position of the largest inductance, whatever the sign of the current. With an inductance that swings between 6 mH and 10 mH and a current of 20 A, it peaks at 0.8 N m, at 45° from that position. This is the reluctance torque.

## Worked example

The DC machine of the course drive; every value is assumed.

1. Constant: $$k$$ = 2.4 V s/rad, which is 2.4 N m/A.
2. Torque at the rated current of 16 A: $$T = k\,i$$ = 38.4 N m.
3. Back-EMF at the rated speed of 156.7 rad/s, which is 1496 rpm: $$e = k\,\omega$$ = 376 V.
4. Power: $$e\,i$$ = 6.0 kW leaves the electrical side and $$T\,\omega$$ = 6.0 kW arrives at the shaft.
5. One coil with the same mean has a peak of 3.77 N m/A. At 30° it gives 52.2 N m and 511 V.
6. Generator: with −16 A at the same speed the torque is −38.4 N m, and the same power flows back.

A calculation on an ideal machine without loss, not a measurement: these are the powers on the two sides of the air gap.

## Try it

```sh
python labs/machines-and-drives/md_force_torque.py
python labs/machines-and-drives/md_force_torque.py --current -16
python labs/machines-and-drives/md_force_torque.py --angle 60
```

The script needs only Python. The values of this lesson are in `machine`, `coil`, `coils` and `reluctance`.

Predict first: at half the speed and the same current, what happens to the torque, to the back-EMF and to the power?

## Check yourself

1. A conductor 0.2 m long carries 30 A across a field of 0.8 T. What force acts on it?
2. A coil of 50 turns lies on a rotor of radius 0.05 m and length 0.2 m in a field of 0.8 T. It carries 5 A and its plane lies along the field. What is its torque?
3. The coil of question 2 turns at 100 rad/s. What voltage is induced in it in that position, and what 60° later?
4. A machine with a constant of 0.5 V s/rad turns at 200 rad/s. Its current, counted into the terminal that the back-EMF makes positive, is −10 A. What are the torque and the power, and is it a motor or a generator?
5. The inductance of a coil is 35 mH + 15 mH × cos 2θ, and the coil carries 4 A. What is the largest torque on the rotor, and at which angles is there none?

<details><summary>Answers</summary>

1. One conductor: $$B\,i\,l$$ = 0.8 T × 30 A × 0.2 m = 4.8 N.
2. $$K = 2NBlr$$ = 2 × 50 × 0.8 T × 0.2 m × 0.05 m = 0.8 Wb. With the plane along the field $$\cos\theta$$ = 1, so $$T$$ = 0.8 Wb × 5 A = 4 N m.
3. $$e = K\omega\cos\theta$$ = 0.8 Wb × 100 rad/s = 80 V; after 60° it is 80 V × cos 60° = 40 V.
4. $$e$$ = 0.5 V s/rad × 200 rad/s = 100 V and $$T$$ = 0.5 N m/A × (−10 A) = −5 N m. The power $$e\,i$$ = −1000 W is negative: the machine is a generator and delivers 1 kW to its terminals.
5. $$dL/d\theta$$ = −30 mH × sin 2θ, so $$T$$ = ½ × (4 A)² × (−0.03 H) × sin 2θ = −0.24 N m × sin 2θ. The torque is −0.24 N m at 45° and +0.24 N m at 135°: opposite signs, and both pull the rotor towards the nearest position of the largest inductance, 0° or 180°. There is none at 0° and at 90°.

</details>

## Where AIPE uses this

The constant of this lesson is the machine constant of the DC machine in the course drive, and every drive lesson of this course starts from $$T = k\,i$$ and $$e = k\,\omega$$. [Losses, efficiency and ratings](losses-efficiency-and-ratings-of-machines.md) adds what is lost between the terminals and the shaft. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. E. Fitzgerald, C. Kingsley and S. D. Umans, *Electric Machinery*, 6th edition, McGraw-Hill, 2003: the chapters on electromechanical energy conversion and on the basics of rotating machines.
- N. Mohan, *Electric Machines and Drives: A First Course*, Wiley, 2012: the chapters on the basic principles of electromechanical energy conversion.
- MIT 6.685 — Electric Machines (Fall 2013), https://ocw.mit.edu/courses/6-685-electric-machines-fall-2013/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

This lesson builds on [Electric and magnetic fields, flux and induction](../../foundations/electromagnetism/fields-flux-and-induction.md) and [Magnetic circuits, inductance and saturation](../../foundations/electromagnetism/magnetic-circuits-and-inductance.md). Next: [Losses, efficiency and ratings: what a nameplate promises](losses-efficiency-and-ratings-of-machines.md).
