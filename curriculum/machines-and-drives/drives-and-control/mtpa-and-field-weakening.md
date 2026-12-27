# More torque per ampere, more speed per volt: MTPA and field weakening

> Module: `md.foc` · Field-oriented control, lesson 2 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/machines-and-drives/md_mtpa_field_weakening.py`

Field-oriented control sets any pair of dq currents in a permanent-magnet machine, but it does not say which pair. This lesson chooses it: the least current for a torque and, above the base speed, the pair that the voltage of the inverter still allows.

## What you will be able to do

- Draw the current limit and the voltage limit in the plane of the two currents, and say how the voltage limit shrinks with speed.
- Find the current angle of most torque per ampere (MTPA) and what it gains over a current on the q axis alone.
- Find the base speed, the current references above it and the largest torque at a speed, and state the risk if the inverter stops switching at high speed.

## The key picture

![A half circle round the origin of a plane of two currents, and four curves like half ellipses, one inside the other, that all close round one point on the negative horizontal axis outside the circle; the smallest leaves only a small part of the circle inside it](../../../assets/machines-and-drives/drives-and-control/md15-plane.svg)

*Figure 1. Current limit and voltage limits of the permanent-magnet machine of the course drive at four speeds. The voltage limits continue to the left beyond the frame.*

The machine is the permanent-magnet machine of the course drive: eight poles, $$\psi$$ = 0.25 Wb, $$L_d$$ = 6 mH, $$L_q$$ = 10 mH, rated 30 N m at 3000 rpm. All its parameters are representative and assumed; they describe no product. Currents and voltages are peak values per phase, the d axis lies on the rotor flux, and torque and power are air-gap values.

The current of the inverter allows 22.68 A: a circle round the origin.

Its DC link of 800 V allows 461.9 V per phase, the end of the linear range ([More from the same DC bus: third-harmonic injection and space-vector modulation](../../power-electronics/ac-dc-and-dc-ac/third-harmonic-injection-and-svm.md)). In steady state and without resistance, the dq model turns that into

$$
(L_d\,i_d + \psi)^2 + (L_q\,i_q)^2
$$

$$
{} \le \left(\frac{V_\text{max}}{\omega}\right)^2
$$

That is an ellipse round $$i_d = -\psi/L_d$$ = −41.7 A. Its half-axes, 36.8 A and 22.1 A at 5000 rpm, shrink in inverse proportion to the electrical frequency $$\omega$$. The lab adds the resistance, which shifts the curve slightly.

## Most torque per ampere

![Three curves against the angle of the current from the q axis: the magnet torque falls like a cosine, the reluctance torque is a low hump, and their sum rises a little to a flat peak at a small angle before it falls](../../../assets/machines-and-drives/drives-and-control/md15-angle.svg)

*Figure 2. Torque of the limit current of 22.68 A against its angle ahead of the q axis.*

The torque has a magnet part and a reluctance part:

$$
T = \tfrac{3}{2}\,p\,\bigl[\psi\,i_q + (L_d - L_q)\,i_d\,i_q\bigr]
$$

Because $$L_q > L_d$$, a negative $$i_d$$ adds torque. Put a current $$I$$ at an angle $$\beta$$ ahead of the q axis, $$i_d = -I\sin\beta$$ and $$i_q = I\cos\beta$$. Setting $$dT/d\beta = 0$$ gives the MTPA angle:

$$
\sin\beta
$$

$$
{} = \frac{-\psi + \sqrt{\psi^2 + 8\,(L_q - L_d)^2 I^2}}{4\,(L_q - L_d)\,I}
$$

At the limit current the angle is 17.4°. The pair −6.77 A, 21.65 A gives 36.0 N m, against 34.0 N m on the q axis alone: 32.5 N m from the magnets and 3.5 N m of reluctance torque.

## The MTPA curve

![The upper half of the current plane with a half circle, two lines of constant torque that rise to the right, and a curve from the origin that leans to the left and ends where the upper line touches the circle](../../../assets/machines-and-drives/drives-and-control/md15-torque-lines.svg)

*Figure 3. Lines of constant torque for 30 N m and 36.0 N m, the current limit and the MTPA curve.*

The MTPA pairs of all currents form the MTPA curve. A line of constant torque comes closest to the origin where it crosses that curve. The rated 30 N m needs 20.00 A on the q axis and 19.18 A on the curve, which saves 8.0 % of the copper loss.

A drive stores the curve as a table from the torque reference to the two current references of field-oriented control.

## Base speed

![Three nearly straight lines of voltage against speed and a dashed level line; the lines reach the level one after the other, each at a dot](../../../assets/machines-and-drives/drives-and-control/md15-base-speed.svg)

*Figure 4. Voltage that three pairs of currents need against the speed; the limit is 461.9 V.*

The voltage a pair needs grows almost in proportion to the speed; where it reaches the limit is the base speed of that pair. For the rated torque on the q axis it is 3386 rpm; for the MTPA pair of the current limit it is 3582 rpm.

The second pair gives more torque and yet a higher base speed: its negative $$i_d$$ lowers the d-axis flux linkage $$L_d i_d + \psi$$. Without any current the back-EMF $$\omega\psi$$ alone reaches the limit at 4411 rpm.

## Above the base speed: field weakening

![Lines of text with the speed, the largest torque, the power and the two currents, above the current plane: a half circle, a curve like a half ellipse that crosses it, a dashed curve from the origin to the circle and a dot where the two limits cross](../../../assets/machines-and-drives/drives-and-control/md15-speed.svg)

*Figure 5. The current plane at one speed, here 5000 rpm, with the pair of largest torque. The voltage limit continues beyond the frame. On the AIPE website the speed can be changed.*

Above its base speed the MTPA pair lies outside the voltage limit. The pair with the largest torque is then where the voltage limit crosses the current circle. As the speed rises it slides along the circle towards the negative d axis: more of the current weakens the flux and less is left for torque.

That is field weakening. At 5000 rpm the pair is −16.64 A, 15.41 A.

## Torque and power against speed

![Two plots over the speed: above, a torque that is level up to a dashed line and then falls to zero at a largest speed; below, a power that rises in a straight line, bends into a broad top above a dashed level line and falls to zero at the same speed](../../../assets/machines-and-drives/drives-and-control/md15-capability.svg)

*Figure 6. Largest torque and its power against the speed, within the current and the voltage of the inverter.*

Up to 3582 rpm the drive can give 36.0 N m. Above, the torque falls, but from 4000 rpm to 6500 rpm the power stays between 14.1 kW and 15.3 kW: nearly constant. That is more than the 10.0 kW of the inverter's operating point, which uses the same current at a lower voltage.

The centre of the voltage limits, −41.7 A, lies outside the current circle. So beyond about 9679 rpm (resistance left out) no pair inside the circle keeps the voltage limit: that is the largest speed.

## The risk at high speed

![A straight line through the origin that rises with the speed and a dashed level line; the area between them, to the right of where they cross, is shaded, and a dot far to the right lies at about twice the level](../../../assets/machines-and-drives/drives-and-control/md15-back-emf.svg)

*Figure 7. Line-to-line peak of the back-EMF against the speed, and the DC-link voltage of 800 V.*

At 9000 rpm the drive holds 461.9 V per phase only by its negative $$i_d$$. The back-EMF alone is 942 V per phase, a line-to-line peak of 1632 V: 2.04 times the DC-link voltage. If the inverter stops switching, the controlled d-axis current is lost and the full back-EMF appears at the terminals.

The diodes of the bridge rectify it into the DC link and charge it beyond what it is built for. Only below 4411 rpm is that peak lower than the DC-link voltage.

## Worked example

The course machine at its current limit of 22.68 A; every value is assumed.

1. On the q axis alone: $$T = \tfrac{3}{2}\,p\,\psi\,i_q$$ = 34.0 N m.
2. MTPA: −6.77 A and 21.65 A give 36.0 N m.
3. Base speed of the rated torque on the q axis: 3386 rpm.
4. Field weakening: 29.3 N m at 5000 rpm and 23.4 N m at 6000 rpm, which is 15.3 kW and 14.7 kW.
5. At 9000 rpm: a back-EMF of 1632 V line to line (peak), 2.04 times the DC-link voltage.

A calculation on a model with constant, assumed parameters, not a measurement: in a real machine saturation changes $$L_q$$ and moves the MTPA angle.

## Try it

```sh
python labs/machines-and-drives/md_mtpa_field_weakening.py
python labs/machines-and-drives/md_mtpa_field_weakening.py --speed 7000
python labs/machines-and-drives/md_mtpa_field_weakening.py --torque 20
```

The script needs only Python. The values of this lesson are in `plane`, `mtpa`, `base_speed`, `at_speed`, `against_speed` and `high_speed`.

Predict first: from 5000 rpm to 7000 rpm, which way does each current move, and does the power rise or fall? Does MTPA save a larger share of the current at 20 N m?

## Check yourself

1. A machine has $$\psi$$ = 0.1 Wb and $$L_d$$ = 2 mH; its inverter allows 40 A. Where is the centre of its voltage limits, and does the voltage limit set a largest speed?
2. A machine with three pole pairs, $$\psi$$ = 0.1 Wb, $$L_d$$ = 2 mH and $$L_q$$ = 5 mH carries $$i_d$$ = −10 A and $$i_q$$ = 20 A. Find the magnet torque, the reluctance torque and their sum.
3. A machine with two pole pairs has $$L_d = L_q$$ = 4 mH and $$\psi$$ = 0.2 Wb. The inverter allows 300 V. Leave the resistance out: what is the base speed of 50 A on the q axis, and where is its MTPA curve?
4. The machine of question 3 runs at twice that base speed without torque. Which $$i_d$$ makes the voltage fit?
5. A machine with four pole pairs and $$\psi$$ = 0.1 Wb runs at 12000 rpm on a DC link of 600 V. What is the line-to-line peak of its back-EMF, and below which speed is it lower than the DC link?

<details><summary>Answers</summary>

1. At $$-\psi/L_d$$ = −0.1 Wb / 2 mH = −50 A. That is outside the circle of 40 A, so yes: beyond some speed no current inside the circle keeps the voltage limit.
2. Magnet torque: 1.5 × 3 × 0.1 Wb × 20 A = 9.0 N m. Reluctance torque: 1.5 × 3 × (2 mH − 5 mH) × (−10 A) × 20 A = 2.7 N m. Sum: 11.7 N m.
3. $$\omega = V_\text{max}/\sqrt{(L_q i_q)^2 + \psi^2}$$ = 300 V / 0.283 Wb = 1061 rad/s electrical, which is 5064 rpm with two pole pairs. With equal inductances there is no reluctance torque: the MTPA curve is the q axis.
4. At 2121 rad/s the flux linkage may be 300 V / 2121 rad/s = 0.141 Wb, so $$L_d i_d$$ = 0.141 Wb − 0.2 Wb and $$i_d$$ = −14.6 A.
5. $$\omega$$ = 4 × 12000 rpm × π/30 = 5027 rad/s, so the back-EMF is 503 V per phase and 871 V line to line, 1.45 times the DC link. It equals 600 V at 600 V / ($$\sqrt{3}$$ × 0.1 Wb) = 3464 rad/s, which is 8270 rpm.

</details>

## Where AIPE uses this

The references found here go to a current loop like the [dq current loop of the inverter](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md). No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. Krishnan, *Permanent Magnet Synchronous and Brushless DC Motor Drives*, CRC Press, 2010: the chapters on control strategies and on flux-weakening operation of the synchronous machine.
- S.-K. Sul, *Control of Electric Machine Drive Systems*, Wiley-IEEE Press, 2011: the chapter on the operating region of AC machines under voltage and current limits.

This lesson builds on the dq model and the field-oriented control of the permanent-magnet machine. Previous: [Field-oriented control of the permanent-magnet machine](field-oriented-control-of-pmsm.md). Next: [Field-oriented control of the induction machine](field-oriented-control-of-induction-machines.md).
