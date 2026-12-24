# The ideal switch and the devices that approximate it

> Module: `pe.devices` · Power semiconductor devices, lesson 1 of 3 · Level: undergraduate · Suggested time: 40 minutes · Lab: `labs/power-electronics/device_quadrants.py`

Every converter is drawn with switches, and every switch has to be built from real semiconductor devices. This lesson says what a switch position asks of a device and which devices can answer.

## What you will be able to do

- Read off a circuit which current directions a switch position carries and which voltage polarities it blocks.
- Choose the device arrangement that covers those quadrants.
- Compare the on-state loss of a MOSFET and an IGBT and choose the blocking voltage with margin.

## The key picture

![Five small current-voltage planes: a diode, a transistor, a transistor with anti-parallel diode, a reverse-blocking switch and a bidirectional switch, each marked with the current directions it carries and the voltage polarities it blocks](../../../assets/power-electronics/devices-and-gate-driving/d1-arrangements.svg)

*Figure 1. Five arrangements of devices. Blue: current carried while on. Orange: voltage blocked while off. Directions are those of a transistor in the same position.*

## Two states and nothing in between

![A current-voltage plane with the on state on the current axis, the off state on the voltage axis and a shaded interior where voltage and current exist together](../../../assets/power-electronics/devices-and-gate-driving/d1-ideal-switch.svg)

*Figure 2. The two states of a switch in the plane of its current $$i$$ and its voltage $$v$$.*

An ideal switch is either on, with current and no voltage, or off, with voltage and no current. In both states the power $$p = v\,i$$ is zero. That is why a converter built from switches can be efficient at all.

A real device comes close. The example of this module is one switch position of a 10 kW three-phase inverter: an 800 V DC link, a phase current of 22.7 A peak, a switching frequency of 10 kHz.

When on, its switch carries 22.7 A at 0.9 V: 21 W. Carrying the same current at the full 800 V would be 18 kW. The device passes through that region only for some tens of nanoseconds in each switching event, which is the subject of lesson 3.

## A position asks for quadrants

![Five switch positions of converters with the current directions and voltage polarities each must handle, and the smallest arrangement that does it](../../../assets/power-electronics/devices-and-gate-driving/d1-positions.svg)

*Figure 3. What five positions ask for. Directions are those of a transistor placed in the position.*

Look at a position in its two states. While on it carries the current the circuit forces through it, in one direction or in both. While off it blocks the voltage the circuit puts across it, of one polarity or of both.

Each combination of a current direction and a voltage polarity is one quadrant of Figure 2. The switch of a buck converter needs one quadrant, and so does its freewheeling position, which needs no gate either: a diode.

Each position of an inverter leg carries the phase current in both directions but always blocks the same polarity. That takes two quadrants: a transistor with a diode across it that conducts the other way, an anti-parallel diode. A MOSFET contains one in its structure, the body diode.

## A resistance or a knee

![On-state voltage against current: two straight lines through the origin for the MOSFET, cold and hot, and a line starting at one volt for the IGBT, crossing the hot MOSFET line at 38 A](../../../assets/power-electronics/devices-and-gate-driving/d1-on-state.svg)

*Figure 4. On-state voltage of the two representative devices.*

No real device reaches the current axis of Figure 2. A MOSFET in the on-state is a resistance $$R_{DS(on)}$$, which rises with temperature. An IGBT, like a diode, has a knee voltage $$V_0$$ before any current flows, and a small slope resistance $$r$$ after it:

$$
v_{MOSFET} = R_{DS(on)}\,i, \qquad v_{IGBT} = V_0 + r\,i
$$

Below the current where the two lines cross, the MOSFET loses less; above it, the IGBT does:

$$
I_x = \frac{V_0}{R_{DS(on)} - r}
$$

A MOSFET can also conduct backwards through its channel, with the same resistance. An IGBT cannot, so its diode carries the reverse current, with a knee of its own.

## Blocking voltage with margin

![Four horizontal bars: DC link 800 V, peak at turn-off 855 V, design limit 960 V, blocking voltage 1200 V](../../../assets/power-electronics/devices-and-gate-driving/d1-voltage-margin.svg)

*Figure 5. The voltages across one position of the inverter.*

The blocking voltage is a limit that must not be crossed even once. A position sees more than the DC-link voltage: every turn-off adds an overshoot, and the DC link itself varies.

A common practice is to keep the peak below about 80 % of the rating. For an 800 V link that leads to the 1200 V class, which is used here at 67 % of its rating.

## Where each class lives

![Rectangles on logarithmic axes of switching frequency and blocking voltage for silicon MOSFETs, silicon IGBTs, silicon-carbide MOSFETs and gallium-nitride transistors, with the 10 kW inverter marked](../../../assets/power-electronics/devices-and-gate-driving/d1-device-classes.svg)

*Figure 6. Where commercial devices of each class are mostly found: an orientation, not a set of limits.*

Silicon MOSFETs serve low voltages at high frequency, and their resistance grows steeply with rated voltage. Silicon IGBTs carry high current at high voltage but switch slowly. Silicon-carbide MOSFETs bring MOSFET behaviour to the voltages of IGBTs, and gallium-nitride transistors push the frequency up at 650 V and below.

The example inverter, with 1200 V devices at 10 kHz, lies where IGBTs and silicon-carbide MOSFETs overlap. The choice between them is made on losses and cost, not on feasibility.

## Worked example

One switch position of a half-bridge leg. It blocks a DC link of 800 V and carries a sinusoidal load current of 22.68 A peak, in both directions. Both devices are representative, with **assumed** figures: a MOSFET with 40 mΩ cold and 56 mΩ at 150 °C, and an IGBT with 1.0 V + 30 mΩ.

1. Quadrants: the current has both signs, the blocked voltage one polarity. A transistor with an anti-parallel diode is needed.
2. Voltage: 800 V is two thirds of the 1200 V rating; the peak at turn-off has to stay below four fifths of it.
3. Drop at the current peak: MOSFET 0.91 V cold and 1.27 V hot; IGBT 1.68 V.
4. Crossover, hot: 1.0 V/(56 − 30) mΩ = 38.5 A. The current of this leg stays below it, so the MOSFET drops less all the time.
5. Average conduction loss, hot, with the MOSFET gated on for both current directions. In an inverter leg its share of on-time swings evenly about one half over the output period, as the inverter module shows, while $$i^2$$ repeats every half period. So the position carries half of the mean square: an RMS current of $$\hat I/2$$ = 11.34 A and a loss of 56 mΩ × 11.34² = 7.20 W.
6. The IGBT and its diode share that current by direction, in a split the inverter module works out; with it the lab finds 11.26 W for the two.

These are model results for devices that describe no product, not measurements.

## Try it

```sh
python labs/power-electronics/device_quadrants.py
python labs/power-electronics/device_quadrants.py --cell buck-rectifier
python labs/power-electronics/device_quadrants.py --current 60
```

The script needs only Python. Predict first: at 60 A and 150 °C, which of the two devices drops less?

## Check yourself

1. A position carries current in one direction only and must block both voltage polarities. How many quadrants is that, and what fits?
2. Why can the freewheeling position of a buck converter be a diode, but a position of an inverter leg cannot?
3. A MOSFET has 25 mΩ when hot, and an IGBT 0.9 V + 15 mΩ. At which current do they drop the same voltage?
4. A 600 V DC link with a turn-off overshoot of 60 V: is a 650 V device acceptable under the 80 % practice?
5. The MOSFET of the example is replaced by two of them in parallel. What happens to the crossover current against the same IGBT?

<details><summary>Answers</summary>

1. Two quadrants. A transistor in series with a diode, or a reverse-blocking device.
2. In the buck converter the current through that position never reverses, and it conducts whenever the switch is off, so no gate is needed. In the inverter leg the current has both directions, so when the position conducts must be decided by a gate signal and not by the direction of the current.
3. 0.9/(0.025 − 0.015) = 90 A.
4. No. The peak of 660 V is above the rating itself; 80 % of 650 V is only 520 V. A higher voltage class is needed.
5. The resistance halves to 28 mΩ when hot, which is below the 30 mΩ slope of the IGBT. The lines no longer cross: the paralleled MOSFETs drop less at every current.

</details>

## Where AIPE uses this

The [AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/tree/v3.6.0) screens devices for a switch position: from the electrical stress of the position and its device records it computes the loss, with the number of parallel devices as a search variable. This module does not use its records; it works with a representative device instead.

[AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) supplies the stress: for every switch position, the voltage it blocks and the average, RMS and peak current it carries. On the AIPE website, [Static Electrical Characterisation](https://aipel.co.uk/resources/blog/static-electrical-characterisation/) describes how the on-state and blocking curves of a real device are measured.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on switch realisation.
- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the overview of power semiconductor switches.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

The inverter this switch position belongs to is built in a later module, [Three-phase inverter and modulation](../ac-dc-and-dc-ac/two-level-inverter-switching-states.md). Next: [Reading a power-device datasheet](reading-a-power-device-datasheet.md).
