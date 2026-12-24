# Estimating conduction and switching loss

> Module: `pe.losses` · Switching losses and efficiency, lesson 1 of 2 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/loss_position.py`

A switch position loses power while it conducts and every time it switches. This lesson turns the device figures of the earlier lessons into watts.

## What you will be able to do

- Compute the conduction loss of a switch position from the phase current and the on-resistance at temperature.
- Average a switching energy that depends on the current over a sinusoidal period.
- Say how the loss moves with junction temperature and with switching frequency.

## The key picture

![Loss of one switch position over one period of the output current: conduction and switching loss add up to 34 W near the current peak, and the mean over the period is 10.1 W](../../../assets/power-electronics/losses-and-thermal/t1-loss-over-period.svg)

*Figure 1. Loss of one switch position of the 10 kW inverter over a period of the phase current.*

## Conduction: resistance times current squared

![Over one period: the square of the phase current, the duty cycle of the position, and their product, whose mean is a quarter of the peak current squared](../../../assets/power-electronics/losses-and-thermal/t1-conduction.svg)

*Figure 2. Current squared, duty cycle of the upper position, and their product.*

While a position is on, its channel carries the phase current $$i = \hat{I}\sin\theta$$, in either direction, with $$\theta$$ the angle within its period. It is on for the duty cycle $$d$$ that the modulation sets. Averaged over a period, $$d\,i^2$$ comes to a quarter of the peak squared, so

$$
P_{cond} = R_{DS(on)}(T_j)\,\frac{\hat{I}^2}{4}
$$

The modulation index and the angle between bridge voltage and current drop out: what one position of a leg does not carry, the other does, and each takes half on average. A device with a knee voltage, an IGBT or a diode, also needs the mean current, as in the lesson on [device currents](../ac-dc-and-dc-ac/inverter-device-and-dc-link-currents.md).

## Switching energy grows with the current

![Switching energy per period against switched current: points from the circuit model and a fitted curve close to them, which starts at 106 microjoules and reaches 878 microjoules at 22.7 A](../../../assets/power-electronics/losses-and-thermal/t1-energy-fit.svg)

*Figure 3. Energy of one turn-on plus one turn-off against the switched current.*

Each switching period costs one turn-on and one turn-off. Their energy, found on the circuit model in the lesson on [switching behaviour](../devices-and-components/conduction-and-switching-behaviour.md), grows with the switched current and does not start at zero: the output capacitances are charged and discharged even at no current.

Three coefficients describe it well enough to average:

$$
E_{sw}(i) = e_0 + e_1\,i + e_2\,i^2
$$

They are a fit and hold for one DC-link voltage, one pair of gate resistances and one temperature. A datasheet gives the same as a curve.

## Averaging over the sine

![Switching loss of one position over a period: it follows the current for half a period, reaches 8.8 W at the peak and is zero in the other half; the mean is 2.85 W](../../../assets/power-electronics/losses-and-thermal/t1-averaging.svg)

*Figure 4. Switching frequency times switching energy over one period of the phase current.*

A position commutates the current only in the half of the fundamental period in which the current flows in its forward direction. In the other half the opposite position of the leg does the hard switching. The mean energy over the fundamental period, times the switching frequency, is

$$
P_{sw} = f_{sw}\left(\frac{e_0}{2} + \frac{e_1\hat{I}}{\pi} + \frac{e_2\hat{I}^2}{4}\right)
$$

The factors 1/2, $$1/\pi$$ and 1/4 are the means of 1, $$\sin\theta$$ and $$\sin^2\theta$$ when only the active half of the period counts. The rule fails at light load: below about a tenth of the rated current the load no longer recharges the switch node within the dead time, and both positions switch hard.

## Temperature

![Conduction, switching and total loss of one position against junction temperature: the total rises from 8.06 W at 25 degrees to 10.11 W at 150 degrees](../../../assets/power-electronics/losses-and-thermal/t1-temperature.svg)

*Figure 5. Loss of one position against junction temperature at rated current.*

The on-resistance of the representative MOSFET rises by a factor of 1.4 from 25 °C to 150 °C, and the conduction loss with it. Its switching energy barely moves in the model. A loss figure therefore needs a temperature.

The right one is the temperature the device reaches, which the last lesson of the next module finds. Until then the loss is taken at 150 °C, a design limit below the 175 °C the device allows.

## Switching frequency

![Loss of one position against switching frequency: conduction is constant, switching rises in proportion, and the two are equal at 25.4 kHz](../../../assets/power-electronics/losses-and-thermal/t1-frequency.svg)

*Figure 6. Loss of one position against switching frequency.*

Conduction loss does not depend on the switching frequency; switching loss and dead-time loss are proportional to it. The frequency at which switching and conduction loss are equal is a useful marker.

## Worked example

One position of the 10 kW inverter: 800 V, 22.68 A peak, 10.05 kHz, gate resistances of 17.3 Ω and 17.7 Ω, 150 ns dead time. The device figures are **assumed**.

1. Conduction at 150 °C: 56.0 mΩ × 22.68²/4 = 56.0 mΩ × 128.6 A² = 7.20 W. At 25 °C, with 40.0 mΩ: 5.14 W. The lesson on device currents counts the current ripple as well, 11.35 A in the position instead of 11.34 A, and finds 5.2 W.
2. Switching energy at 150 °C, from a fit to the circuit model at nine currents of the sine: $$e_0$$ = 106.3 μJ, $$e_1$$ = 24.09 μJ/A, $$e_2$$ = 0.438 μJ/A². At the peak current that is 0.878 mJ per switching period. The fit is made for the average; at almost no current the circuit model gives 130 μJ, more than $$e_0$$.
3. Switching loss: 10.05 kHz × (106.3/2 + 24.09 × 22.68/π + 0.438 × 128.6) μJ = 0.53 W + 1.75 W + 0.57 W = 2.85 W, the value the lesson on [gate driving](../practical-design/gate-drive-requirements.md) found by averaging the circuit model.
4. During the dead time the body diode (3.0 V + 30 mΩ) conducts in place of the channel. That adds $$t_d f_{sw}\,(V_{F0}\,2\hat{I}/\pi + (r_F - R_{DS(on)})\,\hat{I}^2/2)$$ = 0.06 W. Total at 150 °C: 10.105 W. At 25 °C: 8.06 W, a factor of 1.25 less.
5. Shares at 150 °C: 71 % conduction, 28 % switching. Just before the current peak the position loses 34.0 W, 3.4 times its mean.
6. Each kilohertz of switching frequency adds 0.29 W, dead time included. Switching loss equals conduction loss at 25.4 kHz; at 20 kHz the position would lose 12.98 W.

Model results for a device that describes no product, not measurements. The model has no reverse recovery, its switching energy holds at 800 V only, and the current ripple, which would add 0.02 W, is left out.

## Try it

```sh
python labs/power-electronics/loss_position.py
python labs/power-electronics/loss_position.py --t-j 25
python labs/power-electronics/loss_position.py --f-sw 20000 --no-chain
```

The script needs only Python. With the optional AIPE tools of `requirements-labs.txt` it also runs the operating point through them; otherwise it says what it skipped. Predict first: at 20 kHz, which of the three parts of the loss change?

## Check yourself

1. A MOSFET with 25 mΩ at temperature carries a sinusoidal phase current of 40 A peak in an inverter leg. What is the conduction loss of one position?
2. A switching energy is 100 μJ + 20 μJ/A × $$i$$, the peak current is 30 A and the switching frequency 20 kHz. What is the switching loss of one position?
3. Why does the modulation index not appear in the conduction loss of a MOSFET position?
4. A position loses 6 W in conduction and 3 W in switching at 25 °C. The on-resistance doubles by 150 °C and the switching energy stays. What does it lose at 150 °C?
5. At 8 kHz a position loses 8 W in conduction and 2 W in switching. At which switching frequency are the two equal?

<details><summary>Answers</summary>

1. 0.025 Ω × 40²/4 = 10 W.
2. 20 kHz × (100/2 + 20 × 30/π) μJ = 20 kHz × 241 μJ = 4.8 W.
3. The channel conducts in both directions, so the two positions of a leg share the current. Whatever the duty cycle takes from one it gives to the other, and over a period each carries half.
4. 12 W + 3 W = 15 W.
5. Switching loss is proportional to frequency: 2 W × 4 = 8 W at 32 kHz.

</details>

## Where AIPE uses this

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) computes the currents of every switch position, and the [AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/loss-evaluation.md) turns them into conduction and switching loss for a recorded device. With both installed, the lab runs this operating point through them for the Wolfspeed C3M0040120K (record `wolfspeed_c3m0040120k`, database tag v3.6.0): 5.11 W conduction and 4.01 W switching at 25 °C, 8.19 W and 5.16 W at 150 °C.

The tool computes them from the maker's simulation-model tables, scaled to these gate resistances with the maker's formula, which it marks as an approximation. They are not measurements and belong to a different device, so neither set checks the other. The record has no reverse-recovery energy; the result reports that part as not evaluated.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: switching characteristics and losses of power devices.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: switch realisation and switching loss.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous module: [Dead time, Miller turn-on and protection](../practical-design/dead-time-miller-turn-on-and-protection.md). Next: [Loss budget and the efficiency curve](loss-breakdown-and-efficiency-curves.md).
