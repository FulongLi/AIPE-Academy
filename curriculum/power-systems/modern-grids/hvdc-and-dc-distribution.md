# DC networks: from the DC link to HVDC

> Module: `ps.dc-grids` · AC and DC power networks, lesson 1 of 1 · Level: undergraduate · Suggested time: 55 minutes · Lab: `labs/power-systems/ps_dc_network.py`

Every converter has a DC side. This lesson asks what changes when the network itself is DC.

## What you will be able to do

- Compare the transfer of the same power over the same conductors with AC and with DC, and say which limits of AC have no counterpart.
- Describe a DC link between two AC networks by what each of its two converter stations controls.
- Share a load between two sources on a DC bus by voltage droop, find what the cable resistance does to the sharing, and name what is harder with DC: breaking a fault current.

## The key picture

![Two circuits one above the other. Above, a three-phase AC source feeds a load through three conductors, each drawn as an impedance. Below, a DC source feeds the same load through two conductors, each drawn as a resistance.](../../../assets/power-systems/modern-grids/ps19-feeders.svg)

*Figure 1. The same power over the same cable: three conductors with AC, two with DC.*

Take the 10 kW of the converter at bus 4 and the 200 m of cable B from [Lines and cables](../ac-power-networks/lines-and-cables.md). With three-phase AC at 400 V between lines, three conductors each carry 14.43 A, RMS. With DC at 800 V between the poles, the DC link voltage of the course inverter, two conductors carry 12.5 A.

All parameters are representative and assumed, and the results are model results, not a measurement. Only the cable is compared: the converters that a DC feeder needs at its ends are left out.

## The same conductors, AC and DC

![Three horizontal bars of loss on one scale. AC at 400 volts in three conductors and DC at 566 volts in two conductors lose the same; DC at 800 volts in two conductors loses half of that.](../../../assets/power-systems/modern-grids/ps19-compare.svg)

*Figure 2. Loss in cable B for the same power, with the current and the voltage drop of each case.*

Let $$R$$ be the resistance of one conductor in Ω, $$P$$ the power in W, $$V$$ the AC voltage between lines (RMS) and $$V_{dc}$$ the DC voltage between the poles, in V. With the currents $$I$$ of an AC conductor at unity power factor and $$I_{dc}$$, in A, the losses are

$$
P_{AC} = 3 I^2 R = \frac{P^2 R}{V^2}
$$

$$
P_{DC} = 2 I_{dc}^2 R = \frac{2 P^2 R}{V_{dc}^2}
$$

With $$R$$ = 0.064 Ω, AC loses 40 W and DC at 800 V loses 20 W; the voltage drop falls from 0.40 % of the phase voltage to 0.20 % of the voltage between the poles. At unity power factor the cable's reactance does not enter the AC figure to first order.

That sets 800 V against 400 V. At 566 V, the peak of the AC voltage between two lines, DC loses 40 W too, in two conductors instead of three.

Several limits of AC have no counterpart. In steady state the reactance drops no voltage and the capacitance draws no charging current, so of the rule $$r\,p + x\,q$$ only the first term is left. There is no reactive power to carry, no skin effect, and no angle between the two ends to limit a long line.

An AC fault current passes through zero twice in every cycle, and a circuit breaker interrupts it there. A DC fault current has no zero: the breaker must force it to zero and absorb the energy stored in the circuit's inductance.

## A DC link between two AC networks

![A single-line diagram from top to bottom: AC network 1, a busbar, converter station 1, the DC line, converter station 2, a busbar and AC network 2. Arrows show active power along the DC line and reactive power at each station towards its own busbar.](../../../assets/power-systems/modern-grids/ps19-link.svg)

*Figure 3. A DC link: two converter stations and a DC line between two AC networks.*

High-voltage DC transmission (HVDC) is the same idea at transmission scale: a long line, a long cable, or two networks that are not synchronous. Each end is a converter station, built from the converters of [Multilevel inverters](../../power-electronics/ac-dc-and-dc-ac/multilevel-inverters.md).

The DC line stores almost no energy, so the power that enters must leave. One station therefore holds the DC voltage, taking or giving whatever power keeps it. The other sets the power $$P$$, as a [grid-following converter](grid-following-converter-and-pll.md) does.

Stations built from voltage-source converters, as here, also set the reactive power $$Q$$ of their own AC side, since none crosses the DC line; stations with thyristors absorb reactive power and cannot set it freely.

## Two sources on one DC bus: voltage droop

![Two plots. Above, a straight line of voltage falling with current, with a small shaded window. Below, the window enlarged: two points on the line, and from each a vertical bar down to a dashed level, the bus voltage; the bar of source 2 is the longer.](../../../assets/power-systems/modern-grids/ps19-droop-lines.svg)

*Figure 4. Both sources on one droop line, and the drop along each cable down to the bus.*

Two sources that each hold a bus at a fixed voltage would fight over the smallest difference. With droop, source $$k$$ lowers its terminal voltage $$v_k$$ as its current $$i_k$$ grows, from the no-load voltage $$V_0$$:

$$
v_k = V_0 - R_d\, i_k, \qquad R_d = \frac{d\,V_0}{I_r}
$$

Here $$d$$ is the droop, $$I_r$$ the rated current in A and $$R_d$$ the droop resistance in Ω: a number in the control, not a resistor. With 5 % of 800 V at 12.5 A, $$R_d$$ is 3.2 Ω.

Each source reaches the bus through a cable of loop resistance $$R_k$$, so the bus voltage is $$V_b = v_k - R_k i_k$$ and

$$
i_k = \frac{V_0 - V_b}{R_d + R_k}
$$

The cable adds to the droop: the source behind the longer cable sits higher on the line, at a smaller current.

## What the cable resistance does to the sharing

![Two plots against the droop, one above the other. Above, the currents of the two sources, far apart at a small droop and closer as the droop grows. Below, the bus voltage, which falls as the droop grows. A vertical marker stands at a droop of 5 per cent.](../../../assets/power-systems/modern-grids/ps19-sharing.svg)

*Figure 5. Currents of the two sources and bus voltage against the droop. On the AIPE website the droop can be changed.*

The sharing error $$\varepsilon$$ is the difference of the two currents over their sum:

$$
\varepsilon = \frac{i_1 - i_2}{i_1 + i_2} = \frac{R_2 - R_1}{2 R_d + R_1 + R_2}
$$

Without droop the cables alone decide: the error is 33.3 %. A droop of 1 % brings it to 7.69 %, 10 % to 0.97 %. A load of constant power $$P$$ at the bus then fixes the bus voltage as the upper root of

$$
V_b\,(V_0 - V_b)
$$

$$
{} \times \left(\frac{1}{R_d + R_1} + \frac{1}{R_d + R_2}\right) = P
$$

The bus stands at 794.8 V with 1 % and at 756.4 V with 10 %: better sharing is bought with voltage. [Microgrids](microgrid-structure-and-droop-control.md) shares load on an AC island by frequency droop; frequency is the same everywhere, so there the cables do not disturb the sharing.

## Worked example

The DC variant of feeder B; every value is assumed.

1. AC: 10 kW at 400 V between lines and unity power factor is 14.43 A in each of three conductors, which lose 40 W.
2. DC at 800 V between the poles: 12.5 A through a loop of 0.128 Ω loses 20 W.
3. Droop: 5 % of 800 V at the rated 12.5 A is a droop resistance of 3.2 Ω.
4. Two sources with that droop, behind loops of 0.128 Ω and 0.256 Ω, feed a constant-power load of 10 kW. The bus settles at 778.2 V.
5. The sources carry 6.55 A and 6.30 A, a sharing error of 1.89 %.

Model results from assumed data, not a measurement.

## Try it

```sh
python labs/power-systems/ps_dc_network.py
python labs/power-systems/ps_dc_network.py --droop 0.01 --no-sweep
python labs/power-systems/ps_dc_network.py --source-lengths 200 200 --no-sweep
```

The script needs only Python.

Predict first: the third command puts both sources behind 200 m of cable, a variation. What is the sharing error, and does the bus voltage rise or fall?

## Check yourself

1. The power over cable B is doubled to 20 kW. What are the losses with AC at 400 V and with DC at 800 V?
2. At which DC voltage do two conductors lose as much as three conductors with AC at 400 V, and what is that voltage in the AC system?
3. In a DC link, which station decides the power that flows, what does the other one do, and why may the two AC networks have different frequencies?
4. The two sources have a droop of 2 %. Find the droop resistance, the sharing error and the bus voltage for the load of 10 kW.
5. Why is a DC fault current harder to interrupt than an AC one?

<details><summary>Answers</summary>

1. The loss grows with the square of the power: $$4 \times 40$$ = 160 W with AC and $$4 \times 20$$ = 80 W with DC.
2. The two losses are equal when $$V_{dc}^2 = 2V^2$$: $$\sqrt{2} \times 400$$ = 566 V, the peak of the AC voltage between two lines.
3. The station that sets the power decides it. The other holds the DC voltage and so passes on exactly that power, less the loss. Between the two there is only DC, which has no frequency and no phase.
4. $$R_d = 0.02 \times 800 / 12.5$$ = 1.28 Ω. The error is $$0.128 / (2 \times 1.28$$ $${} + 0.128 + 0.256)$$ = 4.35 %, and the bus stands at 790.7 V.
5. It has no zero crossing at which an arc goes out. The breaker must bring the current to zero itself, against the inductance of the circuit, and absorb the energy stored there.

</details>

## Where AIPE uses this

No AIPE tool computes a DC network yet. The DC variant of feeder B stands beside the course network in `labs/power-systems/network_design.py`.

## Sources

Further reading; nothing below is reproduced here.

- MIT 6.061 — Introduction to Electric Power Systems (Spring 2011), https://ocw.mit.edu/courses/6-061-introduction-to-electric-power-systems-spring-2011/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Converter-dominated grids: less inertia, less fault current](low-inertia-systems.md). Next: [Microgrids: islanding, sharing and coming back](microgrid-structure-and-droop-control.md).
