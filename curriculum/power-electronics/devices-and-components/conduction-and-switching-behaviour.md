# Conduction and switching behaviour of MOSFETs and IGBTs

> Module: `pe.devices` · Power semiconductor devices, lesson 3 of 3 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/device_switching.py`

Between its two states a switch carries current and voltage together, for some tens of nanoseconds. This lesson follows one turn-on and one turn-off and finds the energy each one costs.

## What you will be able to do

- Explain the order of events in a hard-switched turn-on and turn-off from the gate charge and the load current.
- Estimate the switching times and energies from datasheet figures, and say where the estimate is wrong.
- Account for the energy of the output capacitances, which no gate drive removes.

## The key picture

![Gate voltage, drain current and drain voltage of a turn-on against time: a delay, then the current rises at full voltage, then the voltage falls while the gate voltage stays near its plateau](../../../assets/power-electronics/devices-and-gate-driving/d3-turn-on.svg)

*Figure 1. Turn-on of the representative MOSFET at 800 V and 22.7 A, from the circuit model. On the AIPE website the gate resistance can be changed.*

## The circuit behind an edge

![One leg with an inductive load: DC link, loop inductance, an upper position that freewheels, the switching MOSFET with its three capacitances, and a gate driver behind a gate resistance](../../../assets/power-electronics/devices-and-gate-driving/d3-circuit.svg)

*Figure 2. The circuit of every hard-switched edge in a leg.*

The load is inductive, so its current $$I_L$$ does not change during an edge. While the MOSFET is off, that current freewheels through the upper position. The upper position stops conducting only once the MOSFET carries all of it.

The gate is a capacitor fed through the gate resistance $$R_G$$. The gate voltage sets how much current the channel can carry: nothing below the threshold $$V_{th}$$, more above it.

## Current first, then voltage

![The path of drain current against drain voltage during turn-on and turn-off, running far from both axes](../../../assets/power-electronics/devices-and-gate-driving/d3-locus.svg)

*Figure 3. Both edges in the current-voltage plane of lesson 1.*

Turn-on has three steps, numbered in Figure 1. First the gate charges to the threshold and nothing else happens. Then the channel current rises with the gate voltage, but the upper diode still conducts, so the drain voltage stays near $$V_{dc}$$.

Only when the channel carries the whole load current can the voltage fall. The falling drain voltage pulls charge out of the gate through $$C_{GD}$$, and this takes all the gate current: the gate voltage stays at its plateau, the Miller plateau. The gate current at the plateau therefore sets the voltage fall time:

$$
I_{G} = \frac{V_{drive} - V_{plateau}}{R_G}, \qquad t_{fv} \approx \frac{Q_{GD}}{I_G}
$$

In Figure 3 this is the path far from both axes.

## Turn-off, with help from the capacitances

![Currents and drain voltage at turn-off: while the voltage rises, the channel current is already lower than the current at the drain terminal](../../../assets/power-electronics/devices-and-gate-driving/d3-turn-off.svg)

*Figure 4. Turn-off at the same operating point.*

Turn-off runs in the opposite order: the voltage rises first, then the current falls. The rising voltage has to charge the output capacitances at the switch node, and the load current does part of that.

The current that charges the capacitances does not flow through the channel. The channel therefore dissipates less than the terminal waveforms suggest. At low load current the channel can be off before the voltage has moved much, and the turn-off is nearly lossless.

## The energy of an edge

![Bars of turn-on and turn-off energy: the estimate against the circuit model](../../../assets/power-electronics/devices-and-gate-driving/d3-energies.svg)

*Figure 5. Energy lost in the channel per event.*

The usual estimate treats both edges as straight lines, which gives a triangle of power:

$$
E \approx \tfrac12\,V_{dc}\,I_L\,(t_{current} + t_{voltage})
$$

At turn-on a second term comes on top. The output capacitance of the device itself is discharged through its channel, and that of the other position is charged from the DC link through it. For two equal devices the loss is

$$
E_{cap} = Q_{oss}\,V_{dc}
$$

where $$Q_{oss}$$ is the output charge of one device at $$V_{dc}$$. It is the same at any speed and at any current.

Figure 5 compares the estimate with the circuit model. At turn-on the estimate is about a quarter too high. At turn-off it is three times too high, because it ignores the current the capacitances take.

## MOSFET and IGBT

![Switching energy per period against load current: the MOSFET starts at 0.13 millijoules at zero current, the IGBT line is about five times as high at the current of the example](../../../assets/power-electronics/devices-and-gate-driving/d3-energy-vs-current.svg)

*Figure 6. Switching energy per period against load current, at 800 V.*

An IGBT switches by the same sequence, with two additions. At turn-off its current has a tail while stored charge recombines. At turn-on it also takes the recovery charge of the diode opposite.

Its datasheet therefore states the energies $$E_{on}$$ and $$E_{off}$$ directly, at a reference voltage and current. To first order they scale in proportion to both. The switching loss is the energy per period times the switching frequency.

## Worked example

The representative MOSFET switching 22.68 A on 800 V, driven up to 18 V through 12 Ω in total, 2 Ω of it inside the device. All device figures are **assumed**; the plateau of 8.12 V and the charges are those of the lesson before.

1. Gate current at the plateau: (18 − 8.12)/12 = 0.823 A.
2. Voltage fall at turn-on: $$Q_{GD}/I_G$$ = 29.8 nC/0.823 A = 36.2 ns. With the current rise before it, 9.9 ns in the lab's estimate, voltage and current overlap for 46.1 ns.
3. Estimated turn-on energy: the overlap triangle $$\tfrac12 V_{dc} I\,t$$ plus $$Q_{oss}V_{dc}$$ gives 548.3 μJ.
4. The circuit model gives 440.7 μJ at turn-on, less than the estimate.
5. Turn-off: the triangle with the turn-off times the lab prints gives 388.0 μJ, the circuit model 129.3 μJ. The estimate ignores the current the capacitances take.
6. One switching period costs 569.9 μJ at this current: the two model energies, added before rounding.

The lab also prints the slopes, the peaks of current and voltage, and the switching energies of the representative IGBT scaled to this voltage and current. Model results for devices that describe no product, not measurements; the model has no reverse recovery and no common-source inductance.

## Try it

```sh
python labs/power-electronics/device_switching.py
python labs/power-electronics/device_switching.py --r-g 20
python labs/power-electronics/device_switching.py --current 5 --no-average
```

The script needs only Python and checks its energy balance. With AIPE Electrical Design installed it compares the overlap formula with that package, and says so when it skips this. Predict first: at 5 A, which edge costs more?

`--r-g` sets the resistance outside the device. `--no-average` leaves out the average over a sinusoidal load current, which the lesson on loss estimation explains.

## Check yourself

1. During the current rise at turn-on, why does the drain voltage stay at the DC-link voltage?
2. $$Q_{GD}$$ = 40 nC, drive 15 V, plateau 6 V, total gate resistance 9 Ω. Estimate the voltage fall time.
3. Two equal devices with $$Q_{oss}$$ = 100 nC switch 400 V at 100 kHz. How much power does the capacitive turn-on loss cost?
4. A double-pulse measurement integrates voltage times current at the device terminals. Does it report the turn-off loss of the channel correctly?
5. The gate resistance is doubled. What happens to the capacitive turn-on loss?

<details><summary>Answers</summary>

1. The freewheeling diode still carries part of the load current, so it is still on and holds the switch node at the rail. It can block only after the channel has taken the whole current.
2. Gate current (15 − 6)/9 = 1 A, so 40 nC/1 A = 40 ns.
3. 100 nC × 400 V = 40 μJ per period, times 100 kHz: 4 W.
4. No. At turn-off it also counts the energy stored in the output capacitance of the device, which is not lost then. That energy is lost at the next turn-on, where the terminal measurement misses it; over a full period the two errors cancel.
5. Nothing. $$Q_{oss}V_{dc}$$ contains neither time nor resistance. Only the overlap part grows.

</details>

## Where AIPE uses this

AIPE Electrical Design contains a first-order loss function for a buck stage, [`aipe_electrical.analysis.losses`](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/src/aipe_electrical/analysis/losses.py), which uses the overlap formula of this lesson; the lab compares its own value with it. The [AIPE Semiconductor Database](https://github.com/AIPE-Labs/AIPE-Semiconductor-Database/tree/v3.6.0) evaluates the conduction and switching loss of a switch position from its device records and reports as a gap whatever the records cannot support. No AIPE tool computes switching waveforms from device capacitances, as this lab does.

[Double-Pulse Testing](https://aipel.co.uk/resources/blog/double-pulse-testing/) on the AIPE website describes how these energies are measured.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: switching characteristics of MOSFETs and IGBTs.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: switching loss.
- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 2nd edition, Springer, 2019.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Reading a power-device datasheet](reading-a-power-device-datasheet.md). Next written lesson: [Buck converter fundamentals](../dc-dc-conversion/buck-converter-fundamentals.md). This device is driven in [What a gate driver must do](../practical-design/gate-drive-requirements.md).
