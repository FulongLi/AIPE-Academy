# High-side driving, bootstrap and isolation

> Module: `pe.gate-driving` · Gate driving and protection, lesson 2 of 3 · Level: undergraduate · Suggested time: 45 minutes · Lab: `labs/power-electronics/gate_drive_high_side.py`

The upper switch of a leg has its source on the switch node, which jumps between the rails. Its driver must ride on those jumps. This lesson sizes the two ways of doing that and says when each one fits.

## What you will be able to do

- Explain why the high-side driver needs a floating supply.
- Size a bootstrap capacitor and find the limits it puts on duty cycle and on-time.
- Choose between bootstrap and an isolated supply, and state the common-mode immunity the isolation needs.

## The key picture

![Two rectangular traces: the switch node jumping between 0 V and 800 V, and the gate voltage of the upper switch, measured against that node, moving only between minus 4 V and plus 18 V](../../../assets/power-electronics/devices-and-gate-driving/d5-floating-reference.svg)

*Figure 1. The switch node, and the gate of the upper switch measured against it.*

## A reference that moves

![A leg with a bootstrap supply: a low-side supply charges a capacitor through a resistor and a diode; the capacitor sits between the supply pin of the upper driver and the switch node](../../../assets/power-electronics/devices-and-gate-driving/d5-bootstrap-circuit.svg)

*Figure 2. Bootstrap supply of the upper driver.*

A gate voltage is always measured against the source of its own device. For the lower switch that is the negative rail, where the controller sits too. For the upper switch it is the switch node $$v_{sw}$$.

The upper driver therefore needs a supply and an input signal that both float on $$v_{sw}$$. The simplest floating supply is a capacitor, shown in Figure 2.

## Bootstrap: recharge while low

![The bootstrap voltage over three switching periods: a step down at each turn-on, a slow fall while the upper switch is on, and a recharge while the lower switch is on](../../../assets/power-electronics/devices-and-gate-driving/d5-bootstrap-voltage.svg)

*Figure 3. Bootstrap voltage with the upper switch on for most of each period.*

While the lower switch is on, the switch node is at the negative rail, and the low-side supply $$V_{CC}$$ charges the bootstrap capacitor through a diode. When the node jumps up, the diode blocks and the capacitor alone feeds the upper driver.

Until the next recharge it must supply the gate charge and the driver's own quiescent current $$I_q$$ for the on-time $$t_{on}$$. For an allowed fall $$\Delta V$$ of its voltage:

$$
C_{boot} \ge \frac{Q_G + I_q\,t_{on}}{\Delta V}
$$

The capacitor also needs time to recharge, a few time constants of the bootstrap resistance and $$C_{boot}$$. The lower switch must stay on at least that long, which caps the duty cycle of the upper one.

## Where bootstrap ends

![Smallest bootstrap capacitance against the on-time without recharge on logarithmic axes: 0.34 microfarads for one switching period, 6.8 for 3.3 milliseconds, 40 for 20 milliseconds](../../../assets/power-electronics/devices-and-gate-driving/d5-capacitance-vs-on-time.svg)

*Figure 4. Smallest bootstrap capacitance against the time without recharge.*

Bootstrap works as long as the lower switch turns on regularly. It fails where the upper switch stays on without limit: at 100 % duty cycle, or in a drive that holds one switch on at standstill. Where it stays on for a known time, as in modulation schemes that hold a leg at one rail for part of the fundamental period, the capacitor has to grow with that time.

It also gives one voltage only. A gate that needs a negative off-state voltage needs more than one diode and one capacitor.

At low voltage with ordinary PWM, bootstrap is the cheapest solution and the usual one.

## An isolated supply

![A block diagram: controller and the primary of an isolated supply at control potential, the supply secondary and the driver on the switch-node side, and an isolation barrier between them with a stray capacitance across it](../../../assets/power-electronics/devices-and-gate-driving/d5-isolated-circuit.svg)

*Figure 5. Isolated driver and isolated supply.*

The general solution gives the upper driver its own small isolated supply, with a positive and a negative output, and sends the gate signal across an isolation barrier. On-time and duty cycle are then unlimited.

The supply has to deliver the drive power found in the lesson before, plus the quiescent power of the driver. That is a fraction of a watt per switch.

## What crosses the barrier

![Current through the barrier capacitance against the voltage slope of the switch node, for 2 picofarads and 10 picofarads, with the slope of the example marked](../../../assets/power-electronics/devices-and-gate-driving/d5-common-mode-current.svg)

*Figure 6. Common-mode current through the barrier capacitance.*

The barrier is not perfect: both the signal isolator and the supply transformer have a small capacitance $$C_{iso}$$ across it. Each jump of the switch node drives a current through it, called common-mode current because it flows in all conductors that cross the barrier alike:

$$
i_{cm} = C_{iso}\,\frac{\mathrm{d}v_{sw}}{\mathrm{d}t}
$$

This current flows into the control side and can corrupt the gate signal. Isolators therefore state a common-mode transient immunity, the slope up to which they pass the signal correctly. It must exceed the steepest slope of the switch node, which is higher than the 10 % to 90 % average, with margin.

## Worked example

The upper switch of one leg of the 10 kW inverter, with the representative MOSFET. All supply, driver and barrier figures are **assumed**, of usual size.

1. Switch node: 800 V. With the gate resistances sized in the lesson before, 17.3 Ω and 17.7 Ω, the turn-on edge averages between 20.0 V/ns and 27.1 V/ns, depending on current and temperature. The steepest part of an edge reaches 40.2 V/ns in the circuit model.
2. Bootstrap voltage: an 18 V supply less 0.8 V of diode drop gives 17.2 V. The gate charge from 0 V to 17.2 V is 68.0 nC.
3. Ordinary PWM: over one period of 99.5 μs the driver draws 1 mA, so the capacitor loses 68.0 nC + 99.5 nC = 167.5 nC. For 0.5 V this needs 0.335 μF; twice that, rounded up to a standard value, is 0.68 μF.
4. Recharge through 5 Ω takes 3 × 5 Ω × 0.68 μF = 10.2 μs. The upper switch can be on for at most 89.7 % of the period.
5. With a 60° clamp at 50 Hz the upper switch stays on for 3.33 ms. The charge is then 3.40 μC and the smallest capacitance 6.80 μF, twenty times more.
6. Isolated supply: 17.2 mW of drive power plus 5 mA × 22 V of quiescent power is 0.127 W.
7. Barrier: at 40.2 V/ns, 2 pF passes 0.080 A and 10 pF passes 0.402 A. With a factor of two, the isolation needs an immunity of about 80 V/ns.

This device needs −4 V when off, so one bootstrap capacitor is not enough: the design takes an isolated supply and an isolated driver. Model results and assumed component values, not measurements.

## Try it

```sh
python labs/power-electronics/gate_drive_high_side.py
python labs/power-electronics/gate_drive_high_side.py --clamp-time 0.02
python labs/power-electronics/gate_drive_high_side.py --f-sw 50000
```

The script needs only Python. Predict first: at 50 kHz, does the smallest bootstrap capacitance rise or fall?

## Check yourself

1. Why can the upper driver not simply be fed from the supply of the lower one?
2. $$Q_G$$ = 50 nC, $$I_q$$ = 0.5 mA, on-time 200 μs, allowed fall 0.3 V. Find the smallest bootstrap capacitance.
3. A leg must run at 100 % duty cycle for seconds. What does that mean for a bootstrap supply?
4. A barrier capacitance of 5 pF and a slope of 50 V/ns: what current flows across the barrier?
5. Why is a high switching speed a burden for the gate-drive isolation?

<details><summary>Answers</summary>

1. Its reference is the switch node, which is at the positive rail while the upper switch is on. A supply referred to the negative rail would then be several hundred volts below where it is needed.
2. Charge 50 nC + 0.5 mA × 200 μs = 150 nC, and 150 nC/0.3 V = 0.5 μF.
3. It cannot work: the capacitor is never recharged, and once its voltage has fallen to the under-voltage threshold the driver switches its output off. An isolated supply is needed, or a charge pump that keeps the capacitor topped up.
4. 5 pF × 50 V/ns = 0.25 A.
5. The common-mode current grows in proportion to the slope, and the isolator passes the signal correctly only up to its rated slope.

</details>

## Where AIPE uses this

No AIPE tool designs a high-side supply yet; this lab is the only place in the AIPE repositories where it is done.

The longest on-time it needs comes from the modulation. Discontinuous modulation, which holds each leg at a rail for 60° at a time and so switches less often, is a further choice of the common signal introduced in the lesson on [third-harmonic injection and space-vector modulation](../ac-dc-and-dc-ac/third-harmonic-injection-and-svm.md); that lesson does not cover it. [AIPE Electrical Design](https://github.com/AIPE-Labs/AIPE-Electrical-Design/blob/v0.6.0/docs/three-phase-inverter.md) computes the gate signals of sine-triangle modulation, where every leg switches in every carrier period.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- N. Mohan, T. M. Undeland and W. P. Robbins, *Power Electronics: Converters, Applications, and Design*, 3rd edition, Wiley, 2003: the chapter on gate and base drive circuits.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [What a gate driver must do](gate-drive-requirements.md). Next: [Dead time, Miller turn-on and protection](dead-time-miller-turn-on-and-protection.md).
