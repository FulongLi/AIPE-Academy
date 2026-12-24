# What a gate driver must do

> Module: `pe.gate-driving` · Gate driving and protection, lesson 1 of 3 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/gate_drive_sizing.py`

A logic signal cannot switch a power device: the gate needs charge, delivered quickly and removed quickly. This lesson sizes the driver that does it and the resistors that set the switching speed.

## What you will be able to do

- Compute the drive power and the peak gate current from the gate charge.
- Choose gate resistances for a wanted voltage slope, separately for turn-on and turn-off.
- State what a slower edge costs in switching loss and what it gains in overshoot.

## The key picture

![A gate loop: a driver that switches between plus 18 V and minus 4 V, a turn-on branch and a turn-off branch each with a resistor and a diode, and inside the device the internal gate resistance and the gate capacitances](../../../assets/power-electronics/devices-and-gate-driving/d4-gate-loop.svg)

*Figure 1. The gate loop with separate resistors for turn-on and turn-off.*

## The gate is a capacitor

![Gate-drive power against switching frequency on logarithmic axes: a straight line through 17 milliwatts at 10 kHz and 171 milliwatts at 100 kHz](../../../assets/power-electronics/devices-and-gate-driving/d4-drive-power.svg)

*Figure 2. Drive power of the representative MOSFET against switching frequency.*

In each switching period the driver puts the gate charge $$Q_G$$ into the gate and takes it out again. The charge comes from the driver supply across the gate voltage swing $$\Delta V_G$$, so the supply delivers

$$
P_{drive} = Q_G\,\Delta V_G\,f_{sw}
$$

All of this power turns into heat in the resistances of the gate loop. The gate resistance does not appear in the formula: it only decides how the heat is shared between the external resistor, the device and the driver.

## Peak current

![Gate current against time during turn-on: a jump to 1.83 A, a decay, a flat part of about 0.7 A while the drain voltage falls, and a decay to zero](../../../assets/power-electronics/devices-and-gate-driving/d4-gate-current.svg)

*Figure 3. Gate current during a turn-on with 10 Ω external resistance, from the circuit model.*

At the instant the driver switches, the whole swing stands across the gate resistance. The driver must be able to deliver that peak:

$$
I_{G,peak} = \frac{\Delta V_G}{R_{G,ext} + R_{G,int}}
$$

The average supply current is tiny, $$Q_G f_{sw}$$, so the peaks come from a capacitor placed directly at the driver. A driver whose current rating is below the peak switches more slowly than the resistor suggests.

## The resistor sets the slope

![Voltage slope against external gate resistance for turn-on and turn-off, falling from about 60 volts per nanosecond at 2 ohms to about 8 at 47 ohms, with the wanted 20 volts per nanosecond marked](../../../assets/power-electronics/devices-and-gate-driving/d4-slope-vs-rg.svg)

*Figure 4. Slope of the drain voltage (10 % to 90 %) against external gate resistance.*

The lesson on [switching behaviour](../devices-and-components/conduction-and-switching-behaviour.md) showed that the drain voltage moves while the gate sits on its plateau, the Miller plateau, at the rate at which the gate current charges $$C_{GD}$$. More gate resistance means less plateau current and a slower edge.

The wanted slope $$\mathrm{d}v/\mathrm{d}t$$ is a design input. It is limited by the insulation of a motor winding, by interference, and by what the isolation of the gate driver itself tolerates, which is the subject of the next lesson.

A first value follows from $$t_{fv} \approx Q_{GD}/I_G$$. The final value is found on the circuit, or here on the circuit model, and it holds for one current and one temperature only.

Below about 9 Ω the turn-on curve of Figure 4 reads low. The fast current rise makes the voltage dip through the 90 % level before the real fall begins, which lengthens the measured time.

## Speed against loss

![Turn-on energy, turn-off energy and their sum against external gate resistance; the sum rises from 0.24 millijoules at 2 ohms to 2.1 millijoules at 47 ohms](../../../assets/power-electronics/devices-and-gate-driving/d4-energy-vs-rg.svg)

*Figure 5. Switching energy against external gate resistance.*

The same resistor sets the switching loss. A slower edge keeps voltage and current together for longer. The overlap part of the turn-on energy grows in proportion to the gate resistance; the turn-off energy starts near zero and grows faster.

Choosing the gate resistance is therefore a trade: a slope the system tolerates, at the lowest loss that allows. The capacitive part $$Q_{oss}V_{dc}$$ stays whatever is chosen.

## Overshoot and two resistors

![Drain voltage at turn-off for two gate resistances, both overshooting 800 V and staying below the design limit of 960 V](../../../assets/power-electronics/devices-and-gate-driving/d4-overshoot.svg)

*Figure 6. Turn-off with 5 Ω and with the resistance sized for 20 V/ns.*

At turn-off the current leaves the loop inductance $$L_\sigma$$ of the commutation path, which adds $$L_\sigma\,\mathrm{d}i/\mathrm{d}t$$ to the drain voltage. The peak must stay below the voltage limit of the device. A short loop does more for this than a large resistor.

Turn-on and turn-off rarely want the same resistance. Two resistors with a diode each, as in Figure 1, set them independently. The last lesson of this module finds that the switch that is off wants a small resistance at its gate, which conflicts with a slope limit and is solved there by a clamp.

## Worked example

The representative MOSFET in the 10 kW inverter, driven between −4 V and 18 V, at 800 V and 22.68 A. Its figures are **assumed**, and so is the wanted slope of 20 V/ns.

1. Drive power: 77.7 nC × 22 V = 1.71 μJ per period, times 10.05 kHz: 17.2 mW. The average supply current is 0.78 mA.
2. Peak current with 10 Ω external and 2 Ω internal: 22/12 = 1.83 A. At a plateau of 8.12 V the estimate is 0.82 A at turn-on and 1.01 A at turn-off.
3. With 10 Ω the circuit model gives 29.1 V/ns at turn-on and 30.4 V/ns at turn-off: too fast. Its gate current while the voltage falls is 0.74 A, less than estimated, because the channel also carries the charging current of the other output capacitance and the plateau lies higher.
4. First value for 20 V/ns: 800 V in 40 ns needs 29.8 nC/40 ns = 0.74 A, so (18 − 8.12)/0.74 = 13.3 Ω in total, 11.3 Ω external.
5. The circuit model needs more: 17.3 Ω at turn-on and 17.7 Ω at turn-off. At a tenth of the current the turn-on edge is steeper, 25.6 V/ns, and at 150 °C it is 21.5 V/ns.
6. Cost: the energy per period at the peak load current rises from 0.570 mJ to 0.878 mJ, a factor of 1.54. Averaged over the sinusoidal current, the switching loss of one position rises from 1.92 W to 2.85 W.
7. Overshoot with the sized resistor: the peak is 842 V, which leaves 118 V to the 960 V limit.

Model results for a device that describes no product, not measurements. The model has no common-source inductance, which in practice slows the edges further.

## Try it

```sh
python labs/power-electronics/gate_drive_sizing.py
python labs/power-electronics/gate_drive_sizing.py --dv-dt 10e9
python labs/power-electronics/gate_drive_sizing.py --f-sw 50000
```

The script needs only Python and confirms each sized resistance by running the circuit model with it. It takes a few seconds. Predict first: at 50 kHz, which results change and which stay?

## Check yourself

1. $$Q_G$$ = 120 nC, gate swing 20 V, 40 kHz. What is the drive power?
2. The same gate is driven through a total of 8 Ω. What peak current must the driver deliver?
3. Doubling the gate resistance: what happens to the drive power?
4. An edge of 800 V is wanted in 40 ns, and $$Q_{GD}$$ = 30 nC. Roughly what gate current is needed at the plateau?
5. The loop inductance is 30 nH and the current falls at 2 A/ns. What overshoot does that add?

<details><summary>Answers</summary>

1. 120 nC × 20 V × 40 kHz = 96 mW.
2. 20/8 = 2.5 A.
3. Nothing. The same charge moves through the same voltage; only the place where the heat appears shifts towards the external resistor.
4. 30 nC/40 ns = 0.75 A.
5. 30 nH × 2 A/ns = 60 V.

</details>

## Where AIPE uses this

No AIPE tool sizes a gate drive yet; this lab is the only place in the AIPE repositories where it is done. The load current and DC-link voltage it starts from are those that [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/component-stress.md) computes for each switch position. On the AIPE website, [Gate Charge, Nonlinear Capacitance and Dynamic On-Resistance](https://aipel.co.uk/resources/blog/gate-charge-capacitance-dynamic-resistance/) describes how the gate charge is measured.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the chapter on gate and base drive circuits.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: switching loss and gate drive.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous module: [Conduction and switching behaviour of MOSFETs and IGBTs](../devices-and-components/conduction-and-switching-behaviour.md). Next: [High-side driving, bootstrap and isolation](high-side-driving-and-isolation.md).
