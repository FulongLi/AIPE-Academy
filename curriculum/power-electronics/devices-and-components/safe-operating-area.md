# Safe operating area

> Module: `pe.devices` · Power semiconductor devices, lesson 6 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/device_soa.py`

A rated voltage and a rated current do not say whether a device may see both together. The safe operating area does: it is the map of voltage and current pairs the device survives, and for how long.

## What you will be able to do

- Name the four limits of a safe-operating-area diagram and say where each comes from.
- Find the power a device may dissipate in a single pulse from its thermal impedance and its case temperature.
- Check a pulse and the path of a switching edge against the area.

## The key picture

![A closed area on logarithmic axes of voltage and current, bounded by a rising line at the left, a horizontal line at the top, a vertical line at the right and three falling lines between them, one for continuous operation and one for each pulse length](../../../assets/power-electronics/devices-inside/a4-area.svg)

*Figure 1. Safe operating area of the representative MOSFET with the case at 25 °C; model lines.*

Four limits enclose the area. At the left, the voltage at a given current cannot be lower than the drop across the on-resistance, taken hot. At the top stands the largest pulse current, which bond wires and chip metal set; at the right the rated voltage, at which the junction breaks down.

Between them runs a limit of power, and it is a different line for every pulse length.

## Why a short pulse may be larger

![A curve on logarithmic axes that rises with the pulse length and flattens at 0.5 kelvin per watt, with three marked points](../../../assets/power-electronics/devices-inside/a4-impedance.svg)

*Figure 2. Thermal impedance from junction to case against the length of a single pulse.*

Power heats the junction, and the junction may not exceed its limit $$T_{j,max}$$. In continuous operation the heat crosses the whole path to the case, with the thermal resistance. In a short pulse it has only reached the chip and what lies next to it, whose heat capacity takes it up.

The thermal impedance $$Z_{th}(t_p)$$ expresses this: the temperature rise per watt at the end of a pulse of length $$t_p$$. With the case at $$T_c$$ the pulse may carry

$$
P_{max}(t_p) = \frac{T_{j,max} - T_c}{Z_{th}(t_p)}
$$

On logarithmic axes a constant power $$v\,i$$ is a straight falling line, and a shorter pulse moves it outwards.

## A hot case shrinks the area

![The area with two of its power lines and one marked point for a pulse of 400 V and 5 A, which lies just inside the line for one millisecond](../../../assets/power-electronics/devices-inside/a4-derating.svg)

*Figure 3. The area with the case at 25 °C and a pulse of 400 V and 5 A for 1 ms. On the AIPE website the case temperature can be changed.*

A datasheet draws its area for a case at room temperature and for single pulses. In a converter the case is hot.

The room left for heating, $$T_{j,max} - T_c$$, is then smaller, and every power line moves inwards in proportion. A pulse that is safe on the printed diagram can be far outside the area of the working device.

## A switching edge in the plane

![The area with two paths across it from the on-state at the left to the off-state at the right; the path of the turn-on bulges above the load current, and both lie well outside the continuous power line](../../../assets/power-electronics/devices-inside/a4-edges.svg)

*Figure 4. Turn-on and turn-off of the inverter leg over the area, from the circuit model. The limits are drawn for a hot junction and the paths for a cool one, so the on-state lies just left of the limit line.*

During a hard-switched edge the device holds the full voltage and carries the full current together, as [the lesson on switching](conduction-and-switching-behaviour.md) showed. Its path crosses the plane far outside the continuous line. For a MOSFET that is allowed because the edge is over within tens of nanoseconds, provided that the path stays below the rated voltage and the largest pulse current.

What limits repeated edges is not this diagram but their average loss, which heats the junction like a continuous power.

## Checking a pulse

![The junction temperature rises steeply and then more slowly during a pulse of one millisecond, ends just below a dashed limit line and falls again](../../../assets/power-electronics/devices-inside/a4-heating.svg)

*Figure 5. Junction temperature during and after the pulse of Figure 3.*

A pulse in which the device holds voltage and current together occurs when a capacitor is charged through it, or in a fault. Its power $$P$$ raises the junction to

$$
T_j = T_c + P\,Z_{th}(t_p)
$$

at its end. The pulse is inside the area when this stays below the limit.

A diagram built from temperature alone is not the whole truth. At high voltage a MOSFET that holds current does not share it evenly over its cells, because a hotter cell conducts more near the threshold; a maker's diagram can lie lower there, as it would for the pulse of Figure 3. Short-circuit withstand time and avalanche energy are separate ratings.

## Worked example

The representative MOSFET of this module with a junction limit of 175 °C. Its figures and its thermal path are assumed and describe no product.

1. Case at 25 °C, continuous operation: 300 W.
2. A pulse of 1 ms: the thermal impedance is 0.0691 K/W, which allows 2171 W.
3. The pulse to check: 400 V and 5 A for 1 ms, which is 2000 W. It heats the junction by 138.2 K, to 163.2 °C: inside the area.
4. The same pulse with the case at 100 °C: only 1086 W are allowed, and the junction would reach 238 °C: outside.
5. The turn-on of the inverter leg reaches 25.8 kW for an instant and lasts 70 ns. It stays below the rated voltage and below the largest pulse current of 100 A.

Model lines from an assumed thermal network, not the diagram of a product and not a measurement. The network says nothing reliable about pulses much shorter than 0.4 ms, so no line is drawn for them.

## Try it

```sh
python labs/power-electronics/device_soa.py
python labs/power-electronics/device_soa.py --case-temperature 100
python labs/power-electronics/device_soa.py --pulse-duration 1e-2 --pulse-current 1.5
```

The script needs only Python and uses no AIPE tool. It takes the device from the device lessons and the thermal path from the thermal lessons, and checks the temperature at the end of the pulse against a stepwise calculation.

Predict first: the pulse lasts 10 ms instead of 1 ms, with the case at 25 °C. Is 2000 W still allowed?

## Check yourself

1. A device has a junction limit of 150 °C and 0.6 K/W from junction to case. The case is at 75 °C. What power may it dissipate continuously?
2. Which current does that allow at 50 V?
3. Its thermal impedance for a pulse of 1 ms is 0.075 K/W. What power may that pulse carry?
4. A pulse of 300 V and 4 A lasts 1 ms, with the case still at 75 °C. Where does the junction end, and is the pulse inside the area?
5. Why may the path of a switching edge leave the continuous area?

<details><summary>Answers</summary>

1. (150 − 75) K/(0.6 K/W) = 125 W.
2. 125 W/50 V = 2.5 A.
3. (150 − 75) K/(0.075 K/W) = 1000 W.
4. 1200 W × 0.075 K/W = 90 K, so the junction ends at 165 °C. That is above the limit: the pulse is outside the area.
5. The continuous line assumes that the power lasts until every part of the thermal path is in equilibrium. An edge lasts tens of nanoseconds, and its energy is taken up by the heat capacity of the chip. What counts for repeated edges is their average power.

</details>

## Where AIPE uses this

[AIPE Thermal Design](https://github.com/AIPE-Labs/AIPE-Thermal-Design/blob/v0.3.2/docs/models.md) computes junction temperature from a loss profile and a Foster or Cauer impedance; [Transient thermal design](../losses-and-thermal/transient-thermal-design.md) uses it for the repetitive loss of the inverter. It has the transient calculation, but neither it nor any other AIPE tool draws a safe operating area or checks a pulse against one today. The lab of this lesson uses the same assumed thermal network as the thermal lessons, and no AIPE tool.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: safe operating areas of the devices.
- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 2nd edition, Springer, 2019: the chapters on power MOSFETs and insulated gate bipolar transistors.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Inside a power MOSFET and an IGBT](mosfet-and-igbt-structure.md). Next: [Capacitors in power converters](capacitors-in-power-converters.md).
