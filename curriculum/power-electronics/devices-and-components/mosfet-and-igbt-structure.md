# Inside a power MOSFET and an IGBT

> Module: `pe.devices` · Power semiconductor devices, lesson 5 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/device_structure.py`

The figures of a datasheet are not independent of each other. On-resistance, blocking voltage, capacitance, the body diode and the tail current all follow from how one layer of the device is built.

## What you will be able to do

- Find the thickness of the drift region and its resistance for a rated voltage, in silicon and in silicon carbide.
- Explain from the structure why the capacitances fall with voltage and where the body diode comes from.
- Explain why an IGBT conducts with a low drop and turns off with a tail current.

## The key picture

![A cross-section drawn as layers: source metal and gate at the top, two p wells with small n-plus regions, a thick n-minus drift region, an n-plus substrate and the drain metal at the bottom; arrows show electrons flowing under the gate and down](../../../assets/power-electronics/devices-inside/s4-cell.svg)

*Figure 1. One cell of a vertical power MOSFET; a schematic drawing, not to scale.*

A chip holds thousands of such cells in parallel. With the gate on, a thin channel under the oxide joins the n-plus source to the drift region, and electrons flow straight down to the drain.

With the gate off, the junction between the p body and the drift region blocks. That same junction is a diode from source to drain: the body diode.

## Field and thickness

![Two triangles of electric field against depth with the same area: a low, long one for silicon and a tall, short one for silicon carbide](../../../assets/power-electronics/devices-inside/s4-field.svg)

*Figure 2. Electric field in the drift region at 1200 V, in silicon and in silicon carbide.*

When the device blocks, the drift region is emptied of carriers and carries an electric field that falls in a straight line with depth. The blocking voltage is the area of that triangle. A material stands a certain critical field $$E_c$$ before it breaks down, so a drift region of thickness $$W$$ blocks at most

$$
V_B = \tfrac12\,E_c\,W
$$

Silicon stands about 0.3 MV/cm and silicon carbide about 2.5 MV/cm. For the same voltage the layer of silicon carbide is far thinner, and it can also be doped more heavily, because the field may fall more steeply in it.

## Resistance grows with the square

![Two parallel rising lines on logarithmic axes, silicon more than two decades above silicon carbide, each with a marked point at 1200 V](../../../assets/power-electronics/devices-inside/s4-resistance.svg)

*Figure 3. Resistance times area of the drift region against rated voltage, marked at 1200 V. On the AIPE website the rated voltage can be changed.*

In the on-state the current crosses the same layer. A thicker and more lightly doped layer blocks more and conducts worse, and the two effects multiply. With the permittivity $$\varepsilon$$ and the electron mobility $$\mu_n$$ of the material, the resistance times the chip area is

$$
R_{on}\,A = \frac{4\,V_B^2}{\varepsilon\,\mu_n\,E_c^3}
$$

The cube of the critical field is why silicon carbide took over the high-voltage MOSFET. A given on-resistance is bought with chip area, and chip area sets cost and capacitance.

The critical field itself falls a little as the doping gets lighter, so real devices grow somewhat faster than the square. Super-junction MOSFETs and field-stop IGBTs shape the field differently and escape this simple triangle. The lab uses mobilities of 1350 and 950 cm²/(V·s) and relative permittivities of 11.7 and 9.7, for silicon and silicon carbide.

## Capacitance that shrinks

![Above, the depletion width growing with the square root of the voltage; below, the capacitance per area falling steeply at first and then slowly](../../../assets/power-electronics/devices-inside/s4-capacitance.svg)

*Figure 4. Depletion width and capacitance per area of the silicon-carbide drift region.*

The emptied part of the drift region, the depletion layer, is the dielectric of a capacitor between drain and source. Its width $$W_d$$ grows with the square root of the voltage $$v$$, so the capacitance per area falls:

$$
\frac{C}{A} = \frac{\varepsilon}{W_d(v)}, \qquad W_d(v) = W\sqrt{v/V_B}
$$

This is the falling curve of [the datasheet lesson](reading-a-power-device-datasheet.md). It also explains why the stored charge and the stored energy have to be taken from the whole curve.

## The IGBT: a flooded drift region

![The same cross-section with a p-plus layer at the bottom instead of the n-plus substrate; besides the electron arrows, arrows point upwards from that layer into the drift region](../../../assets/power-electronics/devices-inside/s4-igbt.svg)

*Figure 5. One cell of an IGBT; a schematic drawing, not to scale.*

An IGBT has the gate structure of a MOSFET, but its bottom layer is p-plus instead of n-plus. That layer injects holes into the drift region while the device is on. The drift region then holds far more carriers than its doping provides, and its resistance collapses.

The price is a junction in the current path: the on-state voltage has a knee of about a volt, as [the first lesson of this module](the-ideal-switch-and-real-devices.md) showed. There is no body diode either, so a separate diode is added in anti-parallel.

## The tail

![Current at turn-off: a dashed line that falls to zero and stays, and a solid line that falls quickly to a few amperes and then decays slowly, with the area under the slow part shaded](../../../assets/power-electronics/devices-inside/s4-tail.svg)

*Figure 6. Current at turn-off of a MOSFET and of an IGBT.*

When the gate turns off, the channel stops supplying electrons at once. The holes stored in the drift region remain: some are swept out as the voltage rises, and the rest disappear slowly, by recombination or through the collector. Until they are gone a tail current flows, while the device already holds the full voltage.

A tail that starts at $$I_0$$ and decays with the time constant $$\tau$$ holds the charge $$Q_{tail} = I_0\,\tau$$, which costs

$$
E_{tail} = V_{dc}\,Q_{tail}
$$

at every turn-off. This is why an IGBT is used at lower switching frequencies than a MOSFET of the same voltage.

## Worked example

A drift region for 1200 V, and the representative MOSFET of this module with its 40 mΩ. The material constants are round values; the tail of the IGBT is assumed. Nothing here is the data of a product.

1. Silicon: a thickness of 80 μm, and a resistance times area of 152.5 mΩ·cm².
2. Silicon carbide: 9.6 μm and 0.452 mΩ·cm².
3. For 40 mΩ the drift region alone would need 3.81 cm² of silicon, a chip far too large, or 1.13 mm² of silicon carbide. Channel, substrate and package add to the resistance of a real device, so a real chip is several times larger than that.
4. IGBT at 800 V: a tail that starts at 3.4 A and decays with a time constant of 250 ns holds 0.85 μC.
5. Energy of the tail: 800 V × 0.85 μC = 0.68 mJ, out of the 1.21 mJ that the representative IGBT loses at turn-off.

A one-dimensional sketch with round constants, not a device simulation and not a measurement.

## Try it

```sh
python labs/power-electronics/device_structure.py
python labs/power-electronics/device_structure.py --blocking-voltage 650
python labs/power-electronics/device_structure.py --tail-time 500e-9
```

The script needs only Python and uses no AIPE tool. It checks that the field triangle holds the blocking voltage and that its depletion capacitance falls as the capacitance law of the representative MOSFET does.

Predict first: a drift region for 650 V instead of 1200 V. Is its resistance times area about half, or much less than half?

## Check yourself

1. How thick is a drift region of silicon carbide that blocks 650 V, with the critical field of this lesson?
2. By what factor does the resistance times area grow from 650 V to 1200 V?
3. A junction capacitance is measured at 100 V. What is left of it at 400 V?
4. The tail of an IGBT starts at 2 A and decays with a time constant of 200 ns, at 600 V. What energy does it cost?
5. Why is a 1200 V switch of silicon usually an IGBT, and one of silicon carbide a MOSFET?

<details><summary>Answers</summary>

1. $$W = 2 V_B/E_c$$ = 2 × 650 V/(2.5 MV/cm) = 5.2 μm.
2. $$(1200/650)^2$$ = 3.41.
3. The depletion layer is twice as wide at four times the voltage, so half the capacitance is left.
4. $$Q_{tail}$$ = 2 A × 200 ns = 0.4 μC, and 600 V × 0.4 μC = 0.24 mJ.
5. At 1200 V the drift region of silicon is so resistive that a MOSFET would need an impractically large chip. Flooding it with holes, as the IGBT does, makes it conduct, at the price of a knee voltage and a tail. In silicon carbide the drift region is thin and heavily doped, so a MOSFET reaches a low resistance without stored charge.

</details>

## Where AIPE uses this

The [AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/tree/v3.6.0) keeps what this structure produces at the terminals: on-resistance, capacitances and switching energies of recorded MOSFETs and IGBTs, each with its conditions. It does not model the inside of a device, and no AIPE tool does. The lab of this lesson is a sketch for understanding, not a design tool.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 2nd edition, Springer, 2019: breakdown voltage, power MOSFETs and insulated gate bipolar transistors.
- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the chapters on semiconductor physics and on the devices.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Power diodes and reverse recovery](power-diodes-and-reverse-recovery.md). Next: [Safe operating area](safe-operating-area.md).
