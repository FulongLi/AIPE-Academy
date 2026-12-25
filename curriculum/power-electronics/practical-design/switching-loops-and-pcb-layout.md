# Switching loops and PCB layout

> Module: `pe.emi-pcb` · EMI and PCB design, lesson 1 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/layout_commutation_loop.py`

A leg that is correct in the schematic can still overstress its devices on the board, because of a few nanohenries in one loop. This lesson finds that loop and lays it out; it prepares for the laboratory and does not replace it.

## What you will be able to do

- Find the commutation loop of a switching cell and explain why its inductance matters.
- Estimate the inductance of a pair of conductors from its geometry, and state the limits of the estimate.
- Predict the overshoot and the ringing frequency at turn-off.

## The key picture

![A circuit: a DC-link capacitor at the left, joined through the dashed stray inductance of a long connection to a decoupling capacitor and a half-bridge leg of two MOSFETs; a thick line marks the loop through decoupling capacitor, upper device and lower device, and the load inductor leaves from the node between the devices](../../../assets/power-electronics/layout-and-emi/e1-loop.svg)

*Figure 1. The commutation loop of one leg, drawn thick: decoupling capacitor, upper device, lower device. The long path to the DC-link capacitor is dashed.*

## The loop that is switched

![Two model curves of the voltage across a device that turns off: with a loop of 20 nanohenries it rises to 842 V and settles; with 96 nanohenries it rises to 943 V and keeps oscillating around the DC-link voltage of 800 V](../../../assets/power-electronics/layout-and-emi/e1-overshoot.svg)

*Figure 2. Turn-off of the lower device from the circuit model, for the loop of the design and for a loop without a capacitor at the devices.*

At every edge the load current $$I_L$$, in A, moves from one device of the leg to the other, as the lesson on [switching behaviour](../devices-and-components/conduction-and-switching-behaviour.md) showed. The load inductor does not notice. The loop of Figure 1 does: its current $$i$$ changes by the whole load current within nanoseconds.

That loop has a stray inductance $$L_\sigma$$, in H, which answers a changing current with a voltage. At turn-off it stands across the device on top of the DC-link voltage $$V_{dc}$$:

$$
v_{DS,peak} \approx V_{dc} + L_\sigma \left\lvert \frac{\mathrm{d}i}{\mathrm{d}t} \right\rvert_{max}
$$

What counts is the steepest slope of the loop current, 2.00 A/ns in the model. The average over the current fall, 0.57 A/ns, would understate the overshoot.

Then the inductance rings with the output capacitance $$C_{oss}$$, in F, of the device that has turned off:

$$
f_{ring} = \frac{1}{2\pi\sqrt{L_\sigma\,C_{oss}}}
$$

Stray inductance in the load path only adds to the far larger load inductor.

## Inductance is geometry

![Two cross-sections to scale: two flat conductors side by side with a gap of 2 mm have 23.2 nanohenries; the same two conductors one above the other, 1.6 mm apart, have 6.0 nanohenries](../../../assets/power-electronics/layout-and-emi/e1-geometry.svg)

*Figure 3. Forward and return conductor side by side and on two layers, to scale, with the inductance of each pair. On the AIPE website the spacing between the layers can be changed.*

Inductance is flux per ampere, and the flux passes between the forward and the return conductor. Take two conductors of width $$w$$ and length $$l$$, one above the other at a spacing $$h$$, all in m. By Ampère's law a current $$I$$ makes the field $$H = I/w$$ between them and almost none outside, so the flux is $$\mu_0 H h l$$ and

$$
L \approx \mu_0\,\frac{h\,l}{w}, \qquad \mu_0 = 4\pi \times 10^{-7}\ \mathrm{H/m}
$$

Short, wide and close together: that is the rule. The formula holds while the width is large against the spacing. The lab integrates the field energy of two flat sheets, which also covers conductors side by side.

Both give the external inductance of a long pair. Ends, vias, the field inside the copper and structures as wide as they are long are left out: a real board needs a field solver or a measurement.

A plane under a conductor arranges this by itself: the return current of a fast edge flows directly beneath the forward current, where it encloses the least field.

## A capacitor at the devices

![Two stacked bars of loop inductance: with the DC-link capacitor only, 96 nanohenries, of which 80 are the path to that capacitor; with a capacitor at the devices, 20 nanohenries](../../../assets/power-electronics/layout-and-emi/e1-decoupling.svg)

*Figure 4. The parts of the loop inductance without and with a decoupling capacitor; every value is assumed or calculated from assumed dimensions.*

The DC-link capacitor is large and therefore some distance away. If the loop closes through it, the long connection is part of the loop: with an assumed 80 nH for it the loop has 96.0 nH and the model peaks at 943 V.

A small capacitor beside the devices closes the loop earlier. The edge then sees only this capacitor, the two packages and the conductors between them.

The capacitor passes the current step on to the DC link in a slow oscillation with the inductance $$L_{dc}$$ of the long path and of the capacitor itself. Meanwhile its voltage moves by at most

$$
\Delta v \le I_L \sqrt{\frac{L_{dc}}{C_{dec}}}
$$

so the capacitance $$C_{dec}$$, in F, must not be too small. With the assumed 100 nF this is 20.8 V at 1.74 MHz, an estimate without damping.

## A short loop buys speed

![Peak voltage against loop inductance from 5 to 120 nanohenries for two gate resistances: both curves rise; the fast one crosses the design limit of 960 V near 60 nanohenries, the slow one near 110](../../../assets/power-electronics/layout-and-emi/e1-speed.svg)

*Figure 5. Peak voltage at turn-off against loop inductance for a fast and for the sized gate resistance, from the circuit model.*

The lesson on [gate-drive requirements](gate-drive-requirements.md) slowed the edges with the gate resistor and paid in switching loss. Where the overshoot limits the speed, the layout decides how slow the edge must be.

With 20.0 nH even 5 Ω at the gate keeps the peak at 862 V, and a turn-off costs 46 μJ instead of 268 μJ. With 96.0 nH the same fast edge reaches 1027 V, above the design limit.

The gate loop of the [driver lessons](dead-time-miller-turn-on-and-protection.md) obeys the same geometry.

## Worked example

One leg of the inverter turns off the peak load current through the sized gate resistor. All layout dimensions and the inductances of packages and capacitor are **assumed** and describe no product.

1. Board: two conductors 10 mm wide and 36 mm long on two layers, 1.6 mm apart. The plane formula gives 7.2 nH; the lab's sheets, whose field bulges out at the edges, give 6.0 nH.
2. Loop: two packages of 5 nH each, the board and 4.0 nH in the capacitor make 20.0 nH, the value of the device lessons.
3. Overshoot: 20.0 nH × 2.00 A/ns = 40.0 V. With the drop across the loop resistance the model peaks at 842 V, below the design limit of 960 V.
4. Ringing: 20.0 nH against the 106 pF of the device at the DC-link voltage gives 109 MHz.
5. Side by side on one layer the same conductors have 23.2 nH, and the peak rises to 868 V.

A model of an assumed layout, not a measurement: the overshoot of a real board is measured, the subject of the lesson on [probing switching waveforms](probing-switching-waveforms.md). This is no guidance on insulation distances or EMC compliance.

## Try it

```sh
python labs/power-electronics/layout_commutation_loop.py
python labs/power-electronics/layout_commutation_loop.py --spacing 0.2e-3
python labs/power-electronics/layout_commutation_loop.py --dc-link-inductance 150e-9 --no-sweep
```

The script needs only Python. It checks its closed form against a numerical sum and its default loop against the gate-drive lab, and stops if one fails. No AIPE tool computes a loop inductance, so it skips no comparison.

Predict first: the second command brings the layers eight times closer. Does the overshoot fall by as much?

## Check yourself

1. In the buck converter of the switching-cell lesson, which components form the commutation loop?
2. Two planes 20 mm wide and 50 mm long lie 0.5 mm apart. Estimate their inductance.
3. A loop of 30 nH rings with an output capacitance of 120 pF. At what frequency?
4. In the worked example the spacing of the layers is halved. Why does the overshoot fall by much less than half?
5. A decoupling capacitor of 47 nF takes a current step of 20 A; the path to the DC link has 100 nH. By how much can its voltage move at most?

<details><summary>Answers</summary>

1. The input capacitor, the upper switch and the lower switch or diode. The inductor and the output capacitor carry a current that does not change during an edge.
2. $$\mu_0 h l / w$$ = 4π × 10⁻⁷ H/m × 0.5 mm × 50 mm/20 mm = 1.57 nH.
3. $$1/(2\pi\sqrt{30\ \mathrm{nH} \times 120\ \mathrm{pF}})$$ = 83.9 MHz.
4. The board is less than a third of the loop. The packages and the capacitor stay, so the loop only falls from 20.0 nH to 17.2 nH.
5. 20 A × √(100 nH/47 nF) = 29.2 V.

</details>

## Where AIPE uses this

The [AIPE PCB Agent](https://github.com/AIPE-Labs/AIPE-PCB-Agent/blob/v0.4.1/docs/pcb-design-rules.md) holds these rules as review rules for its boards: high-frequency capacitors at the half bridge, a minimal commutation loop. Its [loop geometry tool](https://github.com/AIPE-Labs/AIPE-PCB-Agent/blob/v0.4.1/automation/kicad_tools/loop_geometry.py) measures length, layer changes and area of a loop as proxies; the judgement stays a human review.

It extracts no inductance, as its [scope and limits](https://github.com/AIPE-Labs/AIPE-PCB-Agent/blob/v0.4.1/docs/scope-and-limits.md) state, and its boards have not been built or measured. [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) models the inverter with ideal switches. The nanohenries of this lab come from no AIPE tool.

[Double-Pulse Testing](https://aipel.co.uk/resources/blog/double-pulse-testing/) on the AIPE website describes the test that measures the overshoot.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- C. R. Paul, *Inductance: Loop and Partial*, Wiley-IEEE Press, 2010: loop inductance and the partial inductances this lesson leaves out.
- H. W. Ott, *Electromagnetic Compatibility Engineering*, Wiley, 2009: return paths and board layout.
- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: stray inductance and overvoltage at turn-off.
- MIT 6.013 — Electromagnetics and Applications (Fall 2005), https://ocw.mit.edu/courses/6-013-electromagnetics-and-applications-fall-2005/
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above courses. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous lesson: [Dead time, Miller turn-on and protection](dead-time-miller-turn-on-and-protection.md). Next: [Conducted EMI and filter design](conducted-emi-and-filter-design.md).
