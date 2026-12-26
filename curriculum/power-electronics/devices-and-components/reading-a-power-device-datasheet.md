# Reading a power-device datasheet

> Module: `pe.devices` · Power semiconductor devices, lesson 2 of 3 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/device_datasheet.py`

A datasheet states dozens of figures, and each one is true only under the condition printed next to it. This lesson turns the figures that matter into the ones a design needs.

## What you will be able to do

- Find the on-state, capacitance, charge and thermal figures of a MOSFET together with their conditions.
- Convert them to your own conditions: resistance when hot, charge and energy at your voltage.
- Tell what the headline current rating means, and compute the junction temperature at a given loss.

## The key picture

![Four boxes for the groups of figures in a datasheet: limits, on-state, switching and thermal, each with one figure of the representative device and the condition it is stated for](../../../assets/power-electronics/devices-and-gate-driving/d2-datasheet-map.svg)

*Figure 1. Four groups of figures. The yellow line under each is its condition.*

## Resistance when hot

![On-resistance against junction temperature: the typical curve rises from 40 milliohms at 25 degrees to 56 at 150 degrees, the maximum curve lies 30 percent higher](../../../assets/power-electronics/devices-and-gate-driving/d2-r-on-temperature.svg)

*Figure 2. On-resistance of the representative device against junction temperature. On the AIPE website the temperature at which it is read can be changed.*

The headline $$R_{DS(on)}$$ is a typical value at 25 °C and at the full gate voltage. A device at work is hot, and the resistance of the example is then 1.4 times as high. Silicon MOSFETs rise more, often to twice the value.

Typical also means that roughly half of the parts are worse. A design uses the maximum, and where the datasheet gives a maximum only at 25 °C, it is scaled with the same curve.

## Capacitances that shrink

![Input, output and reverse-transfer capacitance against drain-source voltage on logarithmic axes; output and reverse-transfer capacitance fall by more than a decade](../../../assets/power-electronics/devices-and-gate-driving/d2-capacitances.svg)

*Figure 3. The three capacitances a datasheet plots against drain-source voltage.*

A MOSFET has a capacitance between each pair of terminals. Datasheets combine them into three small-signal values measured with the gate at 0 V:

$$
C_{iss} = C_{GS} + C_{GD}, \qquad C_{oss} = C_{DS} + C_{GD}, \qquad C_{rss} = C_{GD}
$$

$$C_{oss}$$ and $$C_{rss}$$ fall steeply as the voltage rises, because the depleted region inside the device widens. A value from the table, stated at one voltage, therefore says little about any other voltage.

## Charge and energy

![Two plots: the charge and the energy of the output capacitance against voltage, each compared with what a constant capacitance would give](../../../assets/power-electronics/devices-and-gate-driving/d2-charge-energy.svg)

*Figure 4. Charge and energy of the output capacitance, and the result of treating it as constant (dashed).*

What a circuit needs is the charge to move the voltage and the energy stored at the end. Both are integrals of the curve in Figure 3:

$$
Q_{oss} = \int_0^{V} C_{oss}\,\mathrm{d}v, \qquad E_{oss} = \int_0^{V} C_{oss}\,v\,\mathrm{d}v
$$

Datasheets often state them directly, or as two equivalent capacitances: $$C_{o(tr)} = Q_{oss}/V$$, related to time, and $$C_{o(er)} = 2E_{oss}/V^2$$, related to energy. The two differ, and both are larger than $$C_{oss}$$ at that voltage.

## The gate-charge curve

![Gate voltage against gate charge: a rise to the plateau, a flat part during which the drain voltage changes, and a second rise to the full gate voltage](../../../assets/power-electronics/devices-and-gate-driving/d2-gate-charge.svg)

*Figure 5. Gate charge of the representative device, with a load current and a drain voltage as in the example.*

The gate-charge curve shows the gate voltage while a constant current charges the gate. It has three parts. $$Q_{GS}$$ brings the gate to the plateau voltage, at which the channel carries the load current.

On the plateau the gate voltage stands still while $$Q_{GD}$$ flows into $$C_{GD}$$ and the drain voltage changes. After that the gate rises to its final value. The total $$Q_G$$ is what the gate driver must deliver each time; the lesson on [what a gate driver must do](../practical-design/gate-drive-requirements.md) builds on it.

The curve depends on its conditions. A higher drain voltage lengthens the plateau, and a higher current raises it.

## What the current rating means

![The continuous current that heats the junction to its limit, against case temperature: 70 A at 25 degrees, 49 A at 100 degrees, zero at 175 degrees](../../../assets/power-electronics/devices-and-gate-driving/d2-current-rating.svg)

*Figure 6. Continuous current rating against case temperature.*

The continuous current on the first page is not a property of the chip alone. It is the current whose loss heats the junction to its limit while the case is held at 25 °C:

$$
I_D = \sqrt{\frac{T_{j,max} - T_c}{R_{th(j\text{-}c)}\,R_{DS(on)}(T_{j,max})}}
$$

Here $$R_{th(j\text{-}c)}$$ is the thermal resistance from junction to case, $$T_c$$ the case temperature and $$T_{j,max}$$ the junction limit. No heatsink holds a case at 25 °C, so the rating at a realistic case temperature is much lower. The usable current also has to leave room for switching loss.

For a design the same relation is read the other way: junction temperature is case temperature plus loss times $$R_{th(j\text{-}c)}$$.

## Worked example

The representative MOSFET of this module at 800 V and the peak load current of the lesson before. Its figures are **assumed**.

1. On-resistance: 40 mΩ typical at room temperature becomes 56.0 mΩ at 150 °C. The maximum is 1.3 times the typical value, and a design uses the maximum.
2. Output capacitance: 2400 pF at zero voltage falls to 106.3 pF at 800 V.
3. Energy stored at 800 V: $$E_{oss}$$ = 45.3 μJ, from the integral over the whole curve and not from the capacitance at one voltage.
4. Gate charge from −4 V to 18 V: $$Q_G$$ = 77.7 nC, of which $$Q_{GD}$$ = 29.8 nC, with the plateau at 8.12 V for this current.
5. Current rating: the headline figure holds only with the case held at room temperature. The lab prints the current for a hotter case, with the power limit and the resistance that enter the formula.
6. In use: the junction lies above the case by the loss times the thermal resistance from junction to case. A loss of 12 W at a case of 100 °C gives 106.0 °C.

Model results for a device that describes no product, not measurements. For a real part, open the maker's own datasheet and read the same figures there, each with its condition.

## Try it

```sh
python labs/power-electronics/device_datasheet.py
python labs/power-electronics/device_datasheet.py --v-ds 400
python labs/power-electronics/device_datasheet.py --t-case 80 --loss 20
```

The script needs only Python. Predict first: at 400 V instead of 800 V, is $$E_{oss}$$ a quarter of its value, less than a quarter, or more?

## Check yourself

1. A datasheet states 30 mΩ at 25 °C and a factor of 1.6 at 150 °C. What is the conduction loss at 20 A RMS when hot?
2. Why is $$C_{o(tr)}$$ larger than $$C_{o(er)}$$ for a capacitance that falls with voltage?
3. A device has 0.8 K/W junction to case and a junction limit of 150 °C. How much may it dissipate at a case temperature of 90 °C?
4. The gate charge is stated at 400 V. Your circuit runs at 800 V. Which part of the charge grows, and why?
5. A datasheet advertises "100 A". Name two reasons why the device cannot switch 100 A continuously in a converter.

<details><summary>Answers</summary>

1. 30 mΩ × 1.6 = 48 mΩ, and 0.048 × 20² = 19.2 W.
2. Charge weights all voltages equally, energy weights the high voltages, where the capacitance is small. The energy-related average is therefore the smaller one.
3. (150 − 90)/0.8 = 75 W.
4. $$Q_{GD}$$: the gate-drain capacitance has to be charged through twice the voltage swing. It grows far less than twofold, here from 22.0 nC to 29.8 nC, because the capacitance is small at high voltage. $$Q_{GS}$$ hardly changes.
5. The figure assumes a case at 25 °C, which no heatsink provides, and it uses the whole temperature budget for conduction loss, leaving nothing for switching loss.

</details>

## Where AIPE uses this

The [AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/tree/v3.6.0) keeps device records the way this lesson asks a reader to take them: every value with its unit, its operating conditions, its source and its rights status. Its command `aipe-devices devices --query` followed by a part number prints one record.

On the AIPE website, [Gate Charge, Nonlinear Capacitance and Dynamic On-Resistance](https://aipel.co.uk/resources/blog/gate-charge-capacitance-dynamic-resistance/) and [Thermal Resistance Measurements](https://aipel.co.uk/resources/blog/steady-state-thermal-resistance/) describe how these figures are measured, and why a measured value depends on its conditions. The loss that enters the thermal step comes from the currents that [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) computes for each position.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 2nd edition, Springer, 2019: device capacitances and on-resistance.
- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the chapters on power MOSFETs and on thermal design.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [The ideal switch and the devices that approximate it](the-ideal-switch-and-real-devices.md). Next: [Conduction and switching behaviour of MOSFETs and IGBTs](conduction-and-switching-behaviour.md).
