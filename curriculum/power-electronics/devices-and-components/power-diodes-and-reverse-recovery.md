# Power diodes and reverse recovery

> Module: `pe.devices` · Power semiconductor devices, lesson 4 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/diode_recovery.py`

A diode that has just carried current does not block at once. For a few tens of nanoseconds it conducts backwards, and the switch on the other side of the leg pays for it.

## What you will be able to do

- Find the peak of the recovery current and the recovery time from the recovery charge and the rate at which the current is taken over.
- Estimate the extra turn-on energy and the peak current of the opposite switch, and the voltage spike when the recovery ends.
- Compare a PiN diode, a Schottky diode and the body diode of a MOSFET as freewheeling diodes.

## The key picture

![The diode current falls in a straight line from the load current through zero to a negative peak and returns to zero; the triangle below zero is shaded](../../../assets/power-electronics/devices-inside/d4-recovery.svg)

*Figure 1. Current of a silicon PiN diode while the switch below it turns on, with the recovery charge shaded; $$t_a$$ and $$t_b$$ are the two parts of the recovery time.*

A PiN diode conducts with a cloud of stored charge in its middle layer. That charge has to be removed before the junction can take voltage. Until then the diode carries current in the reverse direction: the charge under the zero line is the recovery charge $$Q_{rr}$$.

## The opposite switch pays

![Two curves of switch current: a dashed one that rises to the load current and stays, and a solid one that overshoots to a peak before it falls back to the load current](../../../assets/power-electronics/devices-inside/d4-switch.svg)

*Figure 2. Current of the switch that turns on, with the current rising at 1.0 kA/μs; the worked example uses 1.69 kA/μs. On the AIPE website the rate of rise can be changed.*

In a leg, the current the diode gives up is the current the switch takes over, at a rate $$di/dt$$ that the gate drive sets. The recovery current rises at that same rate for the time $$t_a$$ to its peak $$I_{rm}$$, and returns to zero in $$t_b$$. With the softness $$S = t_b/t_a$$, the triangle holds

$$
Q_{rr} = \tfrac12\,I_{rm}\,(t_a + t_b)
$$

$$
\Rightarrow\quad I_{rm} = \sqrt{\frac{2\,Q_{rr}\,di/dt}{1 + S}}
$$

The switch carries the load current and this peak together. A faster turn-on makes the peak higher and shorter.

## The charge is paid for at full voltage

![Three stacked bars: the same turn-on energy at the bottom of each, nothing added for the Schottky diode, a small piece for the body diode and a large one for the PiN diode](../../../assets/power-electronics/devices-inside/d4-energy.svg)

*Figure 3. Energy of one turn-on against three assumed diodes.*

While the diode still conducts, during $$t_a$$, the switch holds the whole DC-link voltage $$V_{dc}$$ and carries the load current $$I$$ and the recovery current. The recovery charge therefore crosses the full voltage, and the load current does so for longer than it would without recovery:

$$
\Delta E_{on} \approx V_{dc}\,\bigl(Q_{rr} + I\,t_a\bigr)
$$

Most of this energy is lost in the switch; the diode itself takes only $$V_{dc}\,I_{rm}\,t_b/6$$ of it. A datasheet lists that small part as the recovery energy of the diode, and the rest is found in the turn-on energy of the switch.

## Soft or snappy

![Three triangles of recovery current with the same area: one deep and ending abruptly, one in between, one shallow with a slow return](../../../assets/power-electronics/devices-inside/d4-snap.svg)

*Figure 4. The same recovery charge with three values of the softness.*

When the stored charge is gone, the recovery current falls back to zero. It flows in the loop of the leg, whose inductance $$L_\sigma$$ answers the fall with a voltage across the diode, on top of the DC link:

$$
\Delta v = L_\sigma\,\frac{I_{rm}}{t_b}
$$

A snappy diode, with a short $$t_b$$, gives a large spike and excites ringing. A soft diode spreads the same charge over a longer return.

## Three kinds of diode

![Three straight lines of forward voltage against current: the PiN and the Schottky diode close together below 2 V at the load current, the body diode well above 3 V](../../../assets/power-electronics/devices-inside/d4-forward.svg)

*Figure 5. Forward voltage of three assumed diodes.*

A silicon PiN diode has a low forward drop because of its stored charge, and that same charge is its recovery charge. A Schottky diode of silicon carbide conducts with majority carriers only: it stores no charge, and at turn-off only its capacitance has to be charged, a small charge that adds to the capacitive part of the turn-on energy. The body diode of a silicon-carbide MOSFET stores little charge but drops much more, so it carries the current only during the dead time, until the channel is turned on.

The body diode of a silicon MOSFET stores far more charge, and hard-switched legs avoid it.

## Worked example

One leg of the inverter of the earlier lessons: 800 V, a load current of 22.7 A, and the turn-on of the circuit model, at which the current rises at 1.69 kA/μs. The freewheeling diode is a silicon PiN diode with a recovery charge of 1.5 μC. All diode figures are assumed and describe no product.

1. Peak of the recovery current, with a softness of 0.5: 58.1 A, reached 34 ns after the diode current crosses zero.
2. Peak current of the switch: 22.7 A + 58.1 A = 80.8 A.
3. Energy of the event: 800 V × (1.5 μC + 22.7 A × 34 ns) = 1.82 mJ. Without recovery the same turn-on costs 0.61 mJ.
4. Spike when the recovery ends: 68 V across the diode, on top of the DC link.
5. Averaged over a period of the phase current, recovery adds about 5.6 W to one position, where switching without it costs about 2.8 W.
6. With the body diode of the MOSFET the event costs 0.32 mJ. With the Schottky diode there is no recovery; charging its capacitance costs 0.06 mJ.

A model with straight edges and assumed charges, not a measurement. In a real diode the recovery charge itself grows with the rate of rise, the current and the temperature.

## Try it

```sh
python labs/power-electronics/diode_recovery.py
python labs/power-electronics/diode_recovery.py --di-dt 5e8
python labs/power-electronics/diode_recovery.py --softness 0.2
```

The script needs only Python and uses no AIPE tool. It takes the leg, its turn-on and its losses without recovery from the labs of the device and loss lessons, and checks that the triangle holds the charge and that the energies add up.

Predict first: the turn-on is slowed to 0.5 kA/μs. Does the peak of the switch current fall, and does the energy of the event fall with it?

## Check yourself

1. A diode has a recovery charge of 0.5 μC and a softness of 1. The current is taken over at 400 A/μs. What is the peak of the recovery current?
2. How long after the zero crossing is that peak reached?
3. The leg works at 400 V with a load current of 10 A. What does the event cost?
4. The leg switches at 20 kHz, and every turn-on costs that energy. What power is that?
5. A slower turn-on lowers the peak current. Why does it not lower the energy of the event?

<details><summary>Answers</summary>

1. $$\sqrt{2 \times 0.5\ \mathrm{\mu C} \times 400\ \mathrm{A/\mu s}/2}$$ = 14.1 A.
2. $$t_a$$ = 14.1 A/(400 A/μs) = 35 ns.
3. 400 V × (0.5 μC + 10 A × 35 ns) = 0.34 mJ.
4. 0.34 mJ × 20 kHz = 6.8 W.
5. The charge $$Q_{rr}$$ crosses the full voltage however fast it is removed. A slower turn-on lengthens $$t_a$$, so the load current flows for longer at full voltage, and that part of the energy grows.

</details>

## Where AIPE uses this

The [AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/blob/v3.6.0/docs/loss-evaluation.md) evaluates conduction and switching loss of a recorded device. Its documentation at that tag says that reverse recovery is not evaluated, because the records carry no recovery energy: the events are counted and reported as a gap. No AIPE tool computes recovery loss today, so the lab of this lesson stands on its own.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: power diodes and their switching characteristics.
- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 2nd edition, Springer, 2019: PiN and Schottky rectifiers.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Conduction and switching behaviour of MOSFETs and IGBTs](conduction-and-switching-behaviour.md). Next: [Inside a power MOSFET and an IGBT](mosfet-and-igbt-structure.md).
