# Grounding and shielding

> Module: `pe.emi-pcb` · EMI and PCB design, lesson 3 of 3 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/emi_grounding.py`

A switch node that jumps by hundreds of volts pushes current through every capacitance it has to its surroundings. That current, called common-mode current because it flows the same way in all conductors of a cable, has to come back. This lesson follows it home and shows how to keep its way out of the circuits that measure and control. It prepares for the laboratory and does not replace it.

## What you will be able to do

- Trace the common-mode current of a jumping node: source, capacitance and return path.
- Estimate the error voltage it raises in a signal that shares a conductor with it.
- Choose where to join a reference and where to tie a shield.

## The key picture

![A circuit: a half-bridge leg on its DC link. From the switch node one dashed capacitor leads up across the gate-driver barrier to the control side with its signal reference, and one leads to the chassis. From the chassis a highlighted capacitor leads straight back to the lower rail, and a second path leads past the protective-earth symbol through a resistor for the supply and round the whole circuit back to the lower rail](../../../assets/power-electronics/layout-and-emi/e3-paths.svg)

*Figure 1. One leg, its stray capacitances (dashed) and the two ways the chassis current returns.*

The signal reference is what the control circuits measure against, the chassis the metal around the converter; protective earth joins the chassis to the building's earth, for safety.

Current flows in loops: for every disturbance, name the source, the coupling and the whole way back.

## Every capacitance carries a pulse

![Above, the switch node rising from zero to 800 V in some tens of nanoseconds, overshooting a little and ringing. Below, three current pulses of one shape that grow during the edge, drop steeply at its end and then swing about zero: at most about 2.6 A through the load cable, 0.9 A from the device tab to the heat sink and 0.3 A through the barrier of the gate driver](../../../assets/power-electronics/layout-and-emi/e3-pulses.svg)

*Figure 2. The edge of the circuit model and the current it drives through three stray capacitances.*

A capacitance $$C$$ (in F) between the switch node and anything else carries a current whenever the node voltage $$v_{sw}$$ moves:

$$
i = C\,\frac{\mathrm{d}v_{sw}}{\mathrm{d}t}
$$

Two surfaces of area $$A$$, a distance $$d$$ apart across an insulator of relative permittivity $$\varepsilon_r$$, have about

$$
C = \varepsilon_0\,\varepsilon_r\,\frac{A}{d}
$$

with $$\varepsilon_0$$ = 8.85 pF/m. The tab of the lower device is the switch node, and it lies on an earthed heat sink behind a thin insulator: with an assumed 200 mm², 0.2 mm and $$\varepsilon_r$$ = 4, a capacitor of 35.4 pF. The load cable adds an assumed 100 pF to its screen, and the isolated driver of the upper switch its barrier, the 10 pF and 2 pF of [High-side driving, bootstrap and isolation](high-side-driving-and-isolation.md).

The edge is the turn-off of the circuit model, as in [Probing switching waveforms](probing-switching-waveforms.md).

## A short way home

![Three curves over 120 nanoseconds: dashed, a pulse of about 3.4 A through the earth conductor without a return capacitor, followed by ringing; with the capacitor, a pulse of similar size through the capacitor, and a current through the earth conductor that rises to only 0.8 A and then decays slowly](../../../assets/power-electronics/layout-and-emi/e3-return.svg)

*Figure 3. The chassis current on its two ways back, with 4.7 nF from the DC link to the chassis. On the AIPE website the capacitor can be changed.*

The chassis current must return to the DC link. Left alone it goes out through the earth conductor and the supply, as conducted noise.

A capacitor from the DC link to the chassis, close to the leg, offers a second way and takes most of the edge. It removes no charge: it returns what it took through the earth path, with the time constant

$$
\tau = R\,(C_s + C_{ret})
$$

where $$R$$ (in Ω) is the supply's resistance to earth, an assumed 25 Ω, $$C_s$$ the stray capacitance and $$C_{ret}$$ the return capacitor. The same charge leaves, later and lower; the filter of [Conducted EMI and filter design](conducted-emi-and-filter-design.md) slows it further.

The capacitor cannot grow freely: it also passes mains-frequency current into the earth conductor, which safety standards limit. The protective-earth conductor is never interrupted to cure noise.

## A shared conductor makes an error

![A curve of voltage against shared length from 1 to 30 millimetres, rising to almost 3 V; at 10 mm it reads 0.7 V. A dashed line near the bottom marks the shunt signal of 45 mV, which the curve passes at about 1 mm](../../../assets/power-electronics/layout-and-emi/e3-shared.svg)

*Figure 4. Voltage along a trace that the barrier current shares with a signal.*

The barrier current flows along the control side's reference conductor to where it joins the power circuit. If a signal returns through a piece of that conductor, the voltage along the piece is added to it: common-impedance coupling.

The piece has a resistance $$R_{sh}$$ (in Ω) and an inductance $$L_{sh}$$ (in H):

$$
v_{err} = R_{sh}\,i + L_{sh}\,\frac{\mathrm{d}i}{\mathrm{d}t}
$$

A trace 0.5 mm wide on its own has somewhat under a nanohenry per millimetre, and an assumed shunt of 2 mΩ gives some tens of millivolts at 22.7 A. The cure is no shared conductor: the signal gets its own pair from the two ends of the shunt.

## Star for the load current, plane for the edge

![Two curves of impedance against frequency from 1 kHz to 100 MHz on logarithmic axes. The lead is flat at about 0.1 ohm and rises above roughly 100 kHz to about 9 ohms at 11 MHz, the bandwidth the edge needs; the plane path lies far lower and reaches 0.09 ohm there](../../../assets/power-electronics/layout-and-emi/e3-star-plane.svg)

*Figure 5. Impedance of a lead on its own and of a path in a plane, both 100 mm long.*

Joining the references at one point, a star, keeps power current out of the signal returns. That matters at low frequency: across the plane path of Figure 5 the load current would drop 55.7 mV, more than the shunt signal.

For the edge it fails: a capacitive current arrives uninvited, and above 122 kHz the lead is an inductor. The edge needs 10.9 MHz and more.

A plane lets each return flow beneath its conductor: a thin loop, little inductance. Use both: an unbroken plane as signal reference, joined to the power circuit at one point near the drivers.

## A shield returns the current to its source

![Three horizontal bars of the peak current into the heat sink: 0.91 A without a shield, 0.11 A with a shield tied to the DC link, and 0.91 A again with the shield tied to the heat sink](../../../assets/power-electronics/layout-and-emi/e3-shield.svg)

*Figure 6. Current into the heat sink from one tab, for three ways of building the insulator.*

An electrostatic shield is a conductor between the jumping node and what it would couple to; where it is connected decides where the node's current goes.

Tied to the heat sink, it changes nothing: 0.91 A as before. Tied to the DC link through an assumed 10 nH, it returns most of the current, and 0.11 A still reaches the heat sink, because that inductance rings with the layer capacitances: keep the connection short.

Such a shield acts on electric coupling only. A changing current also induces a voltage $$M\,\mathrm{d}i/\mathrm{d}t$$ in every loop its field crosses, and the mutual inductance $$M$$ (in H) grows with the loop's area: route signal and return as a close, twisted pair.

## Worked example

One edge of one inverter leg; all stray values and dimensions are **assumed**, describing no product and taken from no standard.

1. The switch node moves 800 V, at 25.6 V/ns where it is steepest.
2. Tab and load cable together are 135.4 pF: 3.47 A into the chassis.
3. With 4.7 nF to the chassis the earth conductor carries 0.80 A at most; without, 3.41 A.
4. The 12 pF of the barrier pass 0.31 A into the control side.
5. Along 10 mm of shared trace that raises 0.74 V, on a shunt signal of 45.4 mV.
6. Across the lead of Figure 5 it raises 11.47 V, across the plane path 112.2 mV.

A calculation with assumed geometry, not a measurement: on a built converter the paths are found by measuring, for instance with a current probe around the earth conductor. This is not compliance guidance.

## Try it

```sh
python labs/power-electronics/emi_grounding.py
python labs/power-electronics/emi_grounding.py --c-return 47e-9
python labs/power-electronics/emi_grounding.py --shared-length 0.002 --star-length 0.05
```

The script needs only Python and no AIPE tool, takes the edge from the device lab and has no optional part to skip. Predict first: with the third command's 2 mm of shared trace, is the error below the shunt signal?

## Check yourself

1. A tab of 150 mm² lies on an insulator 0.3 mm thick with a relative permittivity of 5. What is its capacitance to the heat sink, and what current flows at 30 V/ns?
2. The return capacitor is raised from 4.7 nF to 47 nF. What happens to the peak current in the earth conductor, and to the charge that leaves through it?
3. A current that rises like a sine wave of 20 MHz to a peak of 0.3 A flows through 5 nH that a signal shares. What voltage is added to the signal?
4. Why is a single joining point right for the load current and not enough for the edge?
5. The two wires from a shunt run 5 mm apart beside the commutating conductors. Why does a foil tied at one end not protect them, and what does?

<details><summary>Answers</summary>

1. $$C$$ = 8.85 pF/m × 5 × 150 mm²/0.3 mm = 22.1 pF, and 22.1 pF × 30 V/ns = 0.66 A.
2. The peak falls from 0.80 A to 0.09 A, because the capacitor takes the edge. The charge does not change: it is the stray capacitance times the swing, 108.3 nC, and all of it leaves in the end, over a longer time.
3. The slope of the current is 2π × 20 MHz × 0.3 A = 37.7 A/μs, and 5 nH × 37.7 A/μs = 0.19 V.
4. At low frequency current follows resistance and goes only where a conductor leads it, so one joining point keeps it out of the signal returns. The edge current arrives through capacitance, uses the lead to the joining point as well, and finds it an inductor; only a plane keeps the voltage it raises small.
5. The foil diverts current that arrives through capacitance; the voltage in the loop is induced by the magnetic field passing through it. A smaller loop helps, since the induced voltage falls with its area (the lab prints it against the spacing), and twisting makes successive pieces of the loop cancel.

</details>

## Where AIPE uses this

No AIPE tool computes a common-mode current, a return impedance or a shield today. [AIPE PCB Agent](https://github.com/AIPE-Labs/AIPE-PCB-Agent/blob/v0.4.1/docs/pcb-design-rules.md) keeps layout rules on separating control from power and on separate sensing conductors, for a person to review; by its [statement of scope](https://github.com/AIPE-Labs/AIPE-PCB-Agent/blob/v0.4.1/docs/scope-and-limits.md), EMC is not checked.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- H. W. Ott, *Electromagnetic Compatibility Engineering*, Wiley, 2009: the chapters on grounding, on shielding and on cabling.
- C. R. Paul, *Introduction to Electromagnetic Compatibility*, 2nd edition, Wiley, 2006: the chapters on crosstalk and on shielding.

Previous: [Conducted EMI and filter design](conducted-emi-and-filter-design.md). Next: [Inductor design step by step](../magnetics-design/inductor-design-step-by-step.md).
