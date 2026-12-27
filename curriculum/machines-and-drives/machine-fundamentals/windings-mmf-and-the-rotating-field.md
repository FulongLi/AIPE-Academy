# Windings and the rotating field

> Module: `md.rotating-fields` · Windings and rotating fields, lesson 1 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/machines-and-drives/md_rotating_field.py`

The stator of an AC machine does not move, yet the field it makes turns. This lesson shows how three fixed windings do that, how fast the field turns and how it is reversed.

## What you will be able to do

- Sketch the magnetomotive force of one phase winding round the air gap and name its fundamental.
- Show that three windings 120° apart with balanced currents make a field of constant size that turns, and relate it to the space vector of the inverter lessons.
- Compute the synchronous speed from frequency and pole pairs, and reverse the field by swapping two phases.

## The key picture

![A stator seen along the shaft: three dashed axes for the windings a, b and c, a third of a turn apart, each winding drawn as one coil with a dot or a cross in each side, and a thick arrow through the centre for the field they make together](../../../assets/machines-and-drives/machine-fundamentals/md04-stator.svg)

*Figure 1. A stator seen along the shaft at the instant $$\omega t$$ = 60°; each winding is drawn as one coil.*

The pole pairs and frequencies of this lesson are those of the two AC machines of the course drive (`labs/machines-and-drives/drive_design.py`). All its parameters are representative and assumed; they describe no product. The design holds no winding data, so every field here is relative: the peak that one phase reaches is 1.

## One winding makes a wave round the air gap

![Two plots over one turn of the air gap: the wave of one coil is square, the wave of three coils side by side climbs in steps; a dashed cosine in each plot is the fundamental](../../../assets/machines-and-drives/machine-fundamentals/md04-mmf.svg)

*Figure 2. The MMF of one coil and of 3 coils side by side, with the fundamental of each.*

The magnetomotive force (MMF) at a place $$\theta$$ of the air gap is the current, in ampere-turns, that drives flux across the gap there, as in [Magnetic circuits, inductance and saturation](../../foundations/electromagnetism/magnetic-circuits-and-inductance.md). One coil drives flux outwards on one side of itself and inwards on the other: a square wave between plus and minus half the coil's ampere-turns. Its fundamental, the sine wave of one period per turn that fits it best, is $$4/\pi$$ = 1.27 times as high.

A real winding spreads its turns over several slots. With 3 coils side by side, 20° of $$\theta$$ apart, the wave climbs in steps: its fifth harmonic falls from 20 % of the fundamental to 4.5 %. Its third harmonic only falls from 33 % to 23 %, but with balanced currents those of the three phases cancel in the sum.

From here on only the fundamental counts. With the current $$\cos\omega t$$ in phase a it is

$$
F_a(\theta, t) = \cos\omega t\,\cos\theta
$$

This wave stays at the axis of its winding and only changes size: one phase alone makes a field that pulsates.

## Three windings make a wave that travels

![A sketch of the stator with the currents of this instant and the arrow of the field, and a plot over one turn of the air gap: three cosines fixed at the axes of their windings and their sum, a larger cosine whose peak is marked](../../../assets/machines-and-drives/machine-fundamentals/md04-field.svg)

*Figure 3. The three contributions and their sum at $$\omega t$$ = 60°. On the AIPE website the instant can be changed.*

Windings b and c sit 120° and 240° further round, and their currents come 120° and 240° later, as in [Three-phase system fundamentals: balanced operation, power and the per-unit system](../../power-systems/ac-power-networks/three-phase-fundamentals.md). Add the three waves:

$$
F(\theta, t)
$$

$$
{} = \sum_{k=0}^{2} \cos(\omega t - k\,120^\circ)\,\cos(\theta - k\,120^\circ)
$$

$$
{} = \tfrac32 \cos(\theta - \omega t)
$$

The sum is one wave of the constant size 1.50, and its peak sits at $$\theta = \omega t$$. At the instant of the figure the currents are +0.50, +0.50 and −1.00 of their peak, and the peak of the field is at 60°. The lab finds the same at twelve instants 30° apart.

The reason: each pulsating wave is two waves of size 0.50 that travel in opposite directions. The three forward waves coincide; the three backward waves are 120° apart and cancel.

## Pole pairs set the speed

![Two rings divided into poles marked N and S in turn, one with four poles and one with eight; an arrow round each shows how far the field moves in one period, from one north pole to the next](../../../assets/machines-and-drives/machine-fundamentals/md04-speed.svg)

*Figure 4. The poles of the field in the two AC machines of the course drive.*

So far $$\theta$$ ran through 360° for one north and one south pole. A winding can repeat that pattern $$p$$ times round the stator: the machine then has $$p$$ pole pairs, and $$\theta$$, the electrical angle, is $$p$$ times the angle on the stator. In one period the field still moves one pole pair, which is now only $$1/p$$ of a turn. At the frequency $$f$$ (Hz) its speed in rpm, the synchronous speed, is

$$
n_s = \frac{60\,f}{p}
$$

## Swap two leads and the field turns back

![Two sketches of the same stator at the same instant: at the left the field has turned anticlockwise, at the right, with the currents of b and c exchanged, it has turned clockwise by the same angle](../../../assets/machines-and-drives/machine-fundamentals/md04-reversal.svg)

*Figure 5. The stator at $$\omega t$$ = 60° with the supply as it was, and with two leads swapped.*

Exchange the supply leads of two windings, say b and c. Winding b now carries the current that comes 240° late and winding c the one that comes 120° late.

The sum becomes $$\tfrac32\cos(\theta + \omega t)$$: the same wave, travelling the other way. At the instant of the figure its peak is at 300° where it was at 60°.

## The same field as a space vector

![Three arrows drawn head to tail, one along the axis of each winding and as long as its current, and a fourth arrow from the origin to the end of the chain: their sum, at the angle omega t from the axis of phase a](../../../assets/machines-and-drives/machine-fundamentals/md04-vector.svg)

*Figure 6. The three contributions as arrows along the axes of their windings, at $$\omega t$$ = 40°.*

Draw each contribution as an arrow along the axis of its winding, as long as its current, and add the arrows. With the currents +0.77, +0.17 and −0.94 the sum is an arrow of length 1.50 at 40°: it points at the peak of the field. [From DC to three-phase AC: the two-level bridge](../../power-electronics/ac-dc-and-dc-ac/two-level-inverter-switching-states.md) built its space vector from three phase quantities in the same way, scaled by 2/3:

$$
x_\alpha = \frac{2x_a - x_b - x_c}{3}, \qquad x_\beta = \frac{x_b - x_c}{\sqrt 3}
$$

For these currents the vector has the length 1.00, the peak of the phase current, and the angle 40°. The space vector of the stator currents therefore says where their field points and how strong it is.

## Worked example

The two AC machines of the course drive; every value is assumed.

1. Induction machine: 2 pole pairs at 50 Hz, so $$n_s = 60\,f/p$$ = 1500 rpm.
2. One period lasts 20 ms. In it the field passes one pair of poles: 180° of the stator.
3. Permanent-magnet machine: 4 pole pairs. For 3000 rpm it needs $$f = p\,n_s/60$$ = 200 Hz, and in one period its field moves 90° of the stator.
4. At $$\omega t$$ = 60° the currents are +0.50, +0.50 and −1.00 of their peak. The three waves add up to one of size 1.50 with its peak at 60° of $$\theta$$.
5. On the stator that peak is 30° from the axis of phase a in the induction machine and 15° in the permanent-magnet machine.
6. With two leads swapped the field of the induction machine turns at −1500 rpm.

A calculation on ideal windings with assumed values, not a measurement.

## Try it

```sh
python labs/machines-and-drives/md_rotating_field.py
python labs/machines-and-drives/md_rotating_field.py --angle 150
python labs/machines-and-drives/md_rotating_field.py --frequency 60
```

The script needs only Python; `field` answers for the frequency and pole pairs you give.

Predict first: the induction machine is fed at 60 Hz. How fast does its field turn, and how far round the stator does it move in one period?

## Check yourself

1. A machine with six poles is fed at 50 Hz. How fast does its field turn, and which frequency does it need for 1800 rpm?
2. A four-pole induction machine on a 50 Hz supply turns its fan the wrong way. What do you change, and how fast does the field turn afterwards?
3. Balanced currents with a peak of 10 A flow in a four-pole machine. At $$\omega t$$ = 90°, what are the three currents, and where is the peak of the field?
4. The square wave of one coil steps between ±200 A. How large are its fundamental and its fifth harmonic?
5. At one instant the currents are $$i_a$$ = 6 A, $$i_b$$ = −2 A and $$i_c$$ = −4 A. Find the space vector and say where the peak of the field is.

<details><summary>Answers</summary>

1. Six poles are 3 pole pairs: $$n_s$$ = 60 × 50 Hz / 3 = 1000 rpm. For 1800 rpm, $$f = p\,n_s/60$$ = 3 × 1800 / 60 = 90 Hz.
2. Swap any two of the three supply leads. The field turns as fast as before, 60 × 50 Hz / 2 = 1500 rpm, in the other direction.
3. $$i_a$$ = 10 A × cos 90° = 0 A, $$i_b$$ = 10 A × cos(90° − 120°) = 8.66 A, $$i_c$$ = 10 A × cos(90° − 240°) = −8.66 A. The peak is at $$\theta = \omega t$$ = 90°, which with 2 pole pairs is 45° on the stator from the axis of phase a.
4. Fundamental: $$4/\pi$$ × 200 A = 255 A. Fifth harmonic: a fifth of that, 51 A.
5. $$i_\alpha$$ = (2 × 6 A + 2 A + 4 A)/3 = 6 A and $$i_\beta$$ = (−2 A + 4 A)/√3 = 1.15 A. The vector is 6.11 A long at 10.9° from the axis of phase a, and the peak of the field is there.

</details>

## Where AIPE uses this

The space vector of this lesson is the one [The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) controls, so an inverter with that loop decides where the field of a machine points. What a rotor does in a field that turns faster than it, or exactly with it, is the question each AC machine answers in its own way. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- A. E. Fitzgerald, C. Kingsley and S. D. Umans, *Electric Machinery*, 6th edition, McGraw-Hill, 2003: the chapter on the basics of rotating machines, for the MMF of distributed windings and the rotating field.
- N. Mohan, *Electric Machines and Drives: A First Course*, Wiley, 2012: the chapter that introduces AC machines with space vectors.
- MIT 6.685 — Electric Machines (Fall 2013), https://ocw.mit.edu/courses/6-685-electric-machines-fall-2013/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

This lesson builds on [Three-phase system fundamentals: balanced operation, power and the per-unit system](../../power-systems/ac-power-networks/three-phase-fundamentals.md), [Magnetic circuits, inductance and saturation](../../foundations/electromagnetism/magnetic-circuits-and-inductance.md), [Force, torque and back-EMF: one coil in a field](force-torque-and-back-emf.md) and [From DC to three-phase AC: the two-level bridge](../../power-electronics/ac-dc-and-dc-ac/two-level-inverter-switching-states.md). Previous: [The power transformer: tests, losses and regulation](transformer-tests-losses-and-regulation.md). Next: [The DC machine: armature circuit and torque-speed line](../dc-and-ac-machines/dc-machine-model-and-torque-speed-curve.md).
