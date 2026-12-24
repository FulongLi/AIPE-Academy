# Dead time, Miller turn-on and protection

> Module: `pe.gate-driving` · Gate driving and protection, lesson 3 of 3 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/gate_drive_dead_time.py`

Two switches in series across a DC link must never conduct together, and when something does go wrong the gate drive is the last line of defence. This lesson sets the dead time, keeps the off switch off, and budgets the time to stop a short circuit.

## What you will be able to do

- Set a dead time from the switching delays and state what it costs in voltage and distortion.
- Check whether the switch that is off stays off while the other one turns on, and choose the remedy.
- Budget the detection and turn-off of a short circuit against the withstand time of the device.

## The key picture

![Gate commands of the upper and lower switch over one period with two dead times between them, and the output voltage for the two directions of the current](../../../assets/power-electronics/devices-and-gate-driving/d6-dead-time.svg)

*Figure 1. Gate commands of one leg and its output voltage. The dead time is drawn much too long.*

## How much dead time

![A timeline: the outgoing channel conducts for 66 nanoseconds after its command; without dead time the incoming channel would start after 7 nanoseconds; with 100 nanoseconds of dead time it starts after 107](../../../assets/power-electronics/devices-and-gate-driving/d6-timing.svg)

*Figure 2. When the two channels of the leg conduct, from the circuit model.*

A switch does not stop conducting at its turn-off command: its gate first has to discharge through the plateau, as in lesson 3. It does not start at its command either, but that delay is shorter.

Without a pause the incoming channel would open while the outgoing one still conducts, a short circuit across the DC link in every period. The dead time $$t_d$$ must cover the difference:

$$
t_d \ge t_{off,max} - t_{on,min} + \Delta t_{driver}
$$

with $$\Delta t_{driver}$$ the spread of the driver delays. The longest turn-off and the shortest turn-on over temperature and current are what count.

## What dead time costs

![Loss of fundamental voltage and fifth-harmonic current, both in percent, rising in proportion to the dead time up to 2 microseconds](../../../assets/power-electronics/devices-and-gate-driving/d6-voltage-error.svg)

*Figure 3. Effect of the dead time on the 10 kW inverter.*

During the dead time the leg is not controlled: the load current flows through a diode and picks the rail, as Figure 1 shows. Each period loses or gains one dead time of output voltage, against the direction of the current:

$$
\Delta V = V_{dc}\,t_d\,f_{sw}
$$

Over a fundamental period this error is a square wave in step with the current. Its fundamental, $$\tfrac{4}{\pi}\Delta V$$, takes voltage away; its fifth and seventh harmonics distort the current. Both grow with the switching frequency.

## The off switch is disturbed

![Gate voltage of the off switch while the other switch turns on, for three combinations of off-state resistance and off-state voltage, against the threshold when hot](../../../assets/power-electronics/devices-and-gate-driving/d6-induced-gate.svg)

*Figure 4. Gate voltage of the switch that is off, from the circuit model at 150 °C.*

When one switch turns on, the voltage across the other rises at tens of volts per nanosecond. That slope pushes a current $$C_{GD}\,\mathrm{d}v/\mathrm{d}t$$ into the gate of the switch that is off, and on its way out through the turn-off resistance it lifts the gate voltage.

If the gate reaches the threshold, the switch turns on by itself and both conduct: parasitic or Miller turn-on. The risk is highest when hot, because the threshold falls with temperature.

There are three remedies. A small turn-off resistance, a negative off-state voltage, or a clamp that shorts the gate to the source once it is low.

## A short circuit is limited by the device

![Drain current against drain voltage on a logarithmic voltage axis with the gate fully on: the current follows the on-resistance up to a few volts and is then limited to 185 A, also at 800 V](../../../assets/power-electronics/devices-and-gate-driving/d6-short-circuit.svg)

*Figure 5. Normal operating point and short circuit on the output characteristic.*

If the load is shorted, or both switches of a leg are on, nothing in the circuit limits the current. The device does: with the gate fully on, its channel carries no more than its saturation current.

It carries that current at the full DC-link voltage: more than a hundred kilowatts in a small chip. A device survives this only for its short-circuit withstand time, a few microseconds for a silicon-carbide MOSFET.

## Detect fast, turn off gently

![A time bar from the start of a short circuit: blanking, filter, driver delay and soft turn-off take 0.53 microseconds of the 3 microseconds the device withstands](../../../assets/power-electronics/devices-and-gate-driving/d6-fault-timeline.svg)

*Figure 6. Time budget of the short-circuit protection.*

A desaturation detector watches the voltage across the switch while it is on, and reports a fault if it exceeds a threshold well above the normal value. It must ignore the first moment after turn-on, when the voltage is still falling: the blanking time.

The fault current must then be turned off more slowly than a normal one, because its fall adds $$L_\sigma\,\mathrm{d}i/\mathrm{d}t$$ to the DC-link voltage and it is eight times larger. A larger turn-off resistance used only for faults, a soft turn-off, keeps the peak within the limit.

## Worked example

One leg of the 10 kW inverter with the representative MOSFET, 10 Ω gate resistance. Device figures and all detection times are **assumed**.

1. Timing, worst case of 25 °C and 150 °C: the outgoing channel conducts for up to 65.8 ns; the incoming gate reaches threshold after 7.4 ns at the earliest. The overlap would be 58.4 ns.
2. With 25 ns of driver mismatch the smallest safe dead time is 83.4 ns. The design takes 100 ns.
3. Cost of 100 ns: 800 V × 100 ns × 10.05 kHz = 0.804 V per period, a fundamental error of 1.02 V or 0.31 % of the bridge voltage. A dead time of 2 μs, usual for IGBTs, would cost 6.1 % and add a fifth-harmonic current of 1.04 A, 4.6 % of the fundamental.
4. Induced gate voltage at 150 °C, threshold 2.05 V. With 10 Ω to −4 V the gate peaks at 3.26 V: the switch conducts about 1.16 A for a moment. With 10 Ω to 0 V it peaks at 7.65 V, a full shoot-through. With 2.2 Ω to −4 V it peaks at 1.31 V and stays off.
5. Short circuit: the channel limits at 184.8 A, 8.1 times the load current, which at 800 V is 147.9 kW. In the withstand time of 3 μs that is 0.444 J.
6. A normal turn-off would cut this current at 23.3 A/ns and add 465 V through 20 nH: 1265 V, above the rating. Limiting the peak to 960 V allows 8.0 A/ns, which needs a total gate resistance of 34.9 Ω.
7. Budget: blanking 300 ns, filter 100 ns, driver delay 50 ns and soft turn-off 79 ns: 0.53 μs, 18 % of the withstand time.

The 10 Ω turn-off resistance of lesson 3 fails step 4, so the design takes 2.2 Ω for turn-off and keeps −4 V. Model results, not measurements; the model has no common-source inductance, which adds to the induced gate voltage.

## Try it

```sh
python labs/power-electronics/gate_drive_dead_time.py
python labs/power-electronics/gate_drive_dead_time.py --dead-time 2e-6
python labs/power-electronics/gate_drive_dead_time.py --blanking 1e-6
```

The script needs only Python, and refuses settings that are unsafe. Predict first: what happens with `--dead-time 50e-9`?

## Check yourself

1. A device turns off within 400 ns at the latest and turns on after 80 ns at the earliest; the drivers differ by up to 50 ns. What is the smallest dead time?
2. A 600 V leg switches at 20 kHz with 1 μs of dead time. What is the average voltage error per period?
3. Why is parasitic turn-on more likely in a hot device?
4. Why must the blanking time of a desaturation detector not be made very short?
5. A short-circuit current of 300 A is to be turned off with 25 nH in the loop and at most 150 V of overshoot. What is the fastest allowed fall of the current?

<details><summary>Answers</summary>

1. 400 − 80 + 50 = 370 ns.
2. 600 V × 1 μs × 20 kHz = 12 V.
3. The threshold voltage falls as the temperature rises, so the same induced gate voltage reaches it sooner.
4. Just after turn-on the voltage across the switch is still high because it has not finished falling. A detector that looks too early reports a fault at every normal turn-on.
5. 150 V/25 nH = 6 A/ns.

</details>

## Where AIPE uses this

No AIPE tool sets dead time or protection yet; this lab is the only place in the AIPE repositories where it is done. [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) models the inverter with ideal switches and no dead time, and says so in its assumptions; the voltage error computed here is what that model leaves out. [Double-Pulse Testing](https://aipel.co.uk/resources/blog/double-pulse-testing/) on the AIPE website describes the test in which these delays are measured.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: blanking time and its effect on the output voltage; protection in drive circuits.
- B. J. Baliga, *Fundamentals of Power Semiconductor Devices*, 2nd edition, Springer, 2019: short-circuit behaviour.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [High-side driving, bootstrap and isolation](high-side-driving-and-isolation.md).
