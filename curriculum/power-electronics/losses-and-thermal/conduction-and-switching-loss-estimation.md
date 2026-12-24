# Estimating conduction and switching loss

> Module: `pe.losses` · Switching losses and efficiency, lesson 1 of 2 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/loss_position.py`

A switch position loses power while it conducts and every time it switches. This lesson turns the device figures of the earlier lessons into watts for one position of the 10 kW inverter.

## What you will be able to do

- Compute the conduction loss of a switch position from the phase current and the on-resistance at temperature.
- Average a switching energy that depends on the current over a sinusoidal period.
- Say how the loss moves with junction temperature and with switching frequency.

## The key picture

![Loss of one switch position over one period of the output current: conduction and switching loss add up to 34 W at the current peak, and the mean over the period is 10.1 W](../../../assets/power-electronics/losses-and-thermal/t1-loss-over-period.svg)

*Figure 1. Loss of one switch position of the 10 kW inverter over a period of the output current.*

## Conduction: resistance times current squared

![Over one period: the square of the phase current, the duty cycle of the position, and their product, whose mean is a quarter of the peak current squared](../../../assets/power-electronics/losses-and-thermal/t1-conduction.svg)

*Figure 2. What the channel of the upper position carries: current squared times duty cycle.*

While a position is on, its channel carries the phase current $$i = \hat{I}\sin\theta$$, in either direction. It is on for the duty cycle $$d$$ that the modulation sets. Averaged over a period, $$d\,i^2$$ comes to a quarter of the peak squared, so

$$
P_{cond} = R_{DS(on)}(T_j)\,\frac{\hat{I}^2}{4}
$$

The modulation index and the phase angle drop out: what one position of a leg does not carry, the other does, and each takes half on average. A device with a threshold voltage, an IGBT or a diode, also needs the mean current, as in the lesson on [device currents](../ac-dc-and-dc-ac/inverter-device-and-dc-link-currents.md).

## Switching energy grows with the current

![Switching energy per period against switched current: six points from the circuit model and a fitted curve that starts at 116 microjoules and reaches 868 microjoules at 22.7 A](../../../assets/power-electronics/losses-and-thermal/t1-energy-fit.svg)

*Figure 3. Energy of one turn-on plus one turn-off against the switched current.*

Each switching period costs one turn-on and one turn-off. Their energy, found on the circuit model in the lesson on [switching behaviour](../devices-and-components/conduction-and-switching-behaviour.md), grows with the switched current. It does not start at zero, because the output capacitances are charged even at no current. Three coefficients describe it:

$$
E_{sw}(i) = e_0 + e_1\,i + e_2\,i^2
$$

They hold for one DC-link voltage, one pair of gate resistances and one temperature. A datasheet gives the same information as a curve of switching energy against current.

## Averaging over the sine

![Switching loss of one position over a period: it follows the current for half a period, reaches 8.7 W at the peak and is zero in the other half; the mean is 2.84 W](../../../assets/power-electronics/losses-and-thermal/t1-averaging.svg)

*Figure 4. Switching frequency times switching energy over one period of the phase current.*

A position commutates the current only in the half period in which the current flows in its forward direction. In the other half the opposite position of the leg does the hard switching. The mean over the period, times the switching frequency, is

$$
P_{sw} = f_{sw}\left(\frac{e_0}{2} + \frac{e_1\hat{I}}{\pi} + \frac{e_2\hat{I}^2}{4}\right)
$$

The three factors are the means of 1, $$\sin\theta$$ and $$\sin^2\theta$$ over the period, counted in the active half only.

## Temperature

![Conduction, switching and total loss of one position against junction temperature: the total rises from 8.05 W at 25 degrees to 10.10 W at 150 degrees](../../../assets/power-electronics/losses-and-thermal/t1-temperature.svg)

*Figure 5. Loss of one position against junction temperature at rated current.*

The on-resistance of the representative MOSFET rises by a factor of 1.4 from 25 °C to 150 °C, and the conduction loss with it. Its switching energy barely moves in the model. A loss figure therefore needs a junction temperature.

The honest one is the temperature the device actually reaches, which the last lesson of the next module finds. Until then the loss is taken at the design limit of 150 °C, which errs on the safe side.

## Switching frequency

![Loss of one position against switching frequency: conduction is constant, switching rises in proportion, and the two are equal at 25.5 kHz](../../../assets/power-electronics/losses-and-thermal/t1-frequency.svg)

*Figure 6. Loss of one position against switching frequency.*

Conduction loss does not depend on the switching frequency; switching loss is proportional to it. The frequency at which the two are equal is a useful marker. Far below it a lower on-resistance pays, far above it faster switching does.

## Worked example

One position of the 10 kW inverter: 800 V, 22.68 A peak, 10.05 kHz, gate resistances of 17.3 Ω and 17.7 Ω, 150 ns dead time. The device figures are **assumed**.

1. Conduction at 150 °C: 56.0 mΩ × 22.68²/4 = 56.0 mΩ × 128.6 A² = 7.20 W. At 25 °C, with 40.0 mΩ: 5.14 W.
2. Switching energy at 150 °C, from a fit to six points of the circuit model: $$e_0$$ = 116.2 μJ, $$e_1$$ = 23.79 μJ/A, $$e_2$$ = 0.412 μJ/A². At the peak current that is 0.868 mJ per period.
3. Switching loss: 10.05 kHz × (116.2/2 + 23.79 × 22.68/π + 0.412 × 128.6) μJ = 0.58 W + 1.73 W + 0.53 W = 2.84 W.
4. During the dead time the body diode conducts in place of the channel, which adds 0.06 W. Total at 150 °C: 10.10 W. At 25 °C: 8.05 W, so the hot position loses 1.25 times as much.
5. Shares at 150 °C: 71 % conduction, 28 % switching. At the current peak the position loses 33.9 W, 3.4 times its mean.
6. Each kilohertz of switching frequency adds 0.28 W. Switching loss equals conduction loss at 25.5 kHz; at 20 kHz the position would lose 12.97 W.
7. An IGBT with a diode in the same position: 11.26 W conduction and 9.67 W switching, 20.94 W in all, 2.1 times the MOSFET.

Model results for a device that describes no product, not measurements. The model has no reverse recovery, and its switching energy holds at 800 V only.

## Try it

```sh
python labs/power-electronics/loss_position.py
python labs/power-electronics/loss_position.py --t-j 25
python labs/power-electronics/loss_position.py --f-sw 20000 --no-chain
```

The script needs only Python. With the optional AIPE tools of `requirements-labs.txt` installed it also runs the operating point through them; without them it says what it skipped. Predict first: at 20 kHz, which of the three parts of the loss changes?

## Check yourself

1. A MOSFET with 25 mΩ at temperature carries a sinusoidal phase current of 40 A peak in an inverter leg. What is the conduction loss of one position?
2. A switching energy is 100 μJ + 20 μJ/A × $$i$$, the peak current is 30 A and the switching frequency 20 kHz. What is the switching loss of one position?
3. Why does the modulation index not appear in the conduction loss of a MOSFET position?
4. A position loses 6 W in conduction and 3 W in switching at 25 °C. The on-resistance doubles by 150 °C and the switching energy stays. What does it lose at 150 °C?
5. At 8 kHz a position loses 8 W in conduction and 2 W in switching. At which switching frequency are the two equal?

<details><summary>Answers</summary>

1. 0.025 Ω × 40²/4 = 10 W.
2. 20 kHz × (100/2 + 20 × 30/π) μJ = 20 kHz × 241 μJ = 4.8 W.
3. The channel conducts in both directions, so the two positions of a leg share the current between them. Whatever the duty cycle takes from one it gives to the other, and over a period each carries half.
4. 12 W + 3 W = 15 W.
5. Switching loss is proportional to frequency: 2 W × 4 = 8 W at 32 kHz.

</details>

## Where AIPE uses this

The steps of this lesson exist as tools. [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) computes the currents of every switch position, and the [AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/loss-evaluation.md) turns them into conduction and switching loss for a recorded device. With both installed, the lab runs this operating point through them for the Wolfspeed C3M0040120K (record `wolfspeed_c3m0040120k`, database tag v3.6.0): 5.11 W conduction and 4.01 W switching at 25 °C, 8.19 W and 5.16 W at 150 °C.

Those are values of the maker's simulation model as the database holds them, not measurements, and they belong to a different device from the representative one, so neither set checks the other. The record carries no reverse-recovery energy, and the result reports that part as not evaluated.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: switching characteristics and losses of power devices.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: switch realisation and switching loss.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous module: [Dead time, Miller turn-on and protection](../practical-design/dead-time-miller-turn-on-and-protection.md). Next: [Loss budget and the efficiency curve](loss-breakdown-and-efficiency-curves.md).
