# Current-mode control

> Module: `pe.control` · Feedback and digital control, lesson 2 · Level: undergraduate · Suggested time: 50 minutes · Lab: `labs/power-electronics/control_current_mode.py`

A voltage loop that commands a duty cycle has to work through the resonance of inductor and capacitor. Current-mode control gives the inductor current a loop of its own inside the voltage loop, and the voltage loop is left with a far simpler plant, the response it must control.

## What you will be able to do

- Explain peak current-mode control and say when an error of the inductor current grows.
- Size the compensating ramp that makes such an error die out.
- Describe the plant the voltage loop then sees and what average current-mode control changes.

## The key picture

![Above, a triangular sensed current that rises in each period until it touches a constant control voltage and then falls; below, the switch command, on from each clock instant until the current touches the control voltage](../../../assets/power-electronics/modelling-and-control/k2-peak.svg)

*Figure 1. Peak current-mode control of the 24 V to 12 V converter, with a constant control voltage.*

## An error that comes back each period

![Two triangular currents under the same control level: the steady one repeats, the other starts a little higher, turns off earlier and ends each period further from the steady one, on alternating sides](../../../assets/power-electronics/modelling-and-control/k2-error.svg)

*Figure 2. The input fallen to 19 V (duty cycle 0.63), no ramp: the steady current and the current after an error of 0.06 A.*

A clock turns the upper switch on at the start of each period $$T$$ (s). The inductor current $$i_L$$ (A) is sensed with a gain $$R_s$$ (0.2 V/A here, assumed), and a comparator turns the switch off when $$R_s i_L$$ reaches the control voltage $$v_c$$ (V). The control voltage sets the peak current, not a duty cycle.

Let the current start a period with a small error $$e_0$$ (A) above its steady value. It rises with the slope $$m_1 = (V_{in} - V_{out})/L$$ and meets the control level earlier by $$e_0/m_1$$. It then falls with the slope $$m_2 = V_{out}/L$$ (both in A/s, counted positive) for that much longer:

$$
e_1 = -\frac{m_2}{m_1}\,e_0 = -\frac{D}{1 - D}\,e_0
$$

The second form uses volt-second balance, $$m_1 D = m_2 (1 - D)$$, with $$D$$ the duty cycle. Below a duty cycle of one half the error shrinks each period. Above it the error grows, and long and short pulses alternate at half the switching frequency: subharmonic oscillation.

## The compensating ramp

![The same two currents with a threshold that falls during each period and jumps back at the clock: the current with the error meets it earlier and higher, and after three periods the two currents nearly coincide](../../../assets/power-electronics/modelling-and-control/k2-ramp.svg)

*Figure 3. The same case with a ramp of 50 % of the falling slope. On the AIPE website the ramp can be changed.*

The cure is a threshold that falls during the period: a ramp is subtracted from the control voltage, with the slope $$m_c$$ (A/s) in terms of current. The current with the error meets the threshold earlier by $$e_0/(m_1 + m_c)$$, at a point that is higher by $$m_c$$ times that:

$$
e_1 = -\frac{m_2 - m_c}{m_1 + m_c}\,e_0
$$

With $$m_c = m_2/2$$ this factor is smaller than one in size at every duty cycle. With $$m_c = m_2$$ the threshold runs parallel to the falling current, and the error is gone after one period. More ramp is not better: the steeper it is, the less the current decides.

## The plant the voltage loop sees

![Two Bode plots. Duty-cycle control: a flat magnitude with a resonant peak and a phase that drops towards minus 180 degrees. Current-mode control: a magnitude that falls with a single slope and a phase near minus 90 degrees, with measured dots on it](../../../assets/power-electronics/modelling-and-control/k2-plant.svg)

*Figure 4. Control voltage to output voltage of the running converter under duty-cycle control and under current-mode control.*

With the current loop closed, the control voltage commands a current. The inductor acts as a current source $$v_c/R_s$$ that feeds the load $$R$$ (Ω) in parallel with the capacitor branch of impedance $$Z_C$$ (Ω), series resistance included:

$$
\frac{\hat v_{out}}{\hat v_c} \approx \frac{1}{R_s}\,\frac{R\,Z_C}{R + Z_C}
$$

The resonance is gone. One pole remains, at 328 Hz, set by capacitor and load, and the zero of the capacitor branch at 31.8 kHz. The phase of this model never passes −90°, where duty-cycle control fell towards −180°.

At this duty cycle the ramp alone makes the source imperfect: the low-frequency gain falls from 27.6 dB to 26.9 dB and the pole moves to 354 Hz. The model also leaves out that the current loop acts once per period: at 10 kHz the phase measured on the simulation lags it by 9.2°, and by more towards half the switching frequency.

## A type 2 is enough

![Output voltage against time for a load step: both loops dip by about the same amount within the first periods; the current-mode loop is back at 12 V in about half the time the voltage-mode loop needs](../../../assets/power-electronics/modelling-and-control/k2-step.svg)

*Figure 5. Load step from 2.5 A to 3 A at the start of a switching period: the type-2 loop of this lesson and the type-3 voltage-mode loop.*

A plant with one pole needs no double phase lead. An integrator, a zero at 2.0 kHz and a pole on the zero of the capacitor branch form a type 2. The zero lies at a fifth of the 10 kHz crossover: low enough to return most of the integrator's phase, high enough for a quick recovery.

The model gives a phase margin of 80.7°; with the plant point measured at the crossover it is 71.5°. After the step the output dips by 62.2 mV and is back within 5 mV after 0.22 ms. The voltage-mode loop gives 60.5 mV and 0.45 ms: equal crossovers give nearly equal dips, and the recovery follows each compensator's zeros, which lie higher here.

## Average current-mode control

![A triangular inductor current under a falling threshold that starts at the commanded current in each period; the peak lies below the command and the average lower still, the gap between command and average shaded](../../../assets/power-electronics/modelling-and-control/k2-average.svg)

*Figure 6. Commanded current, threshold and average of the inductor current at the operating point.*

Peak control commands the peak. The average, which the load receives, lies lower by half the ripple, and the ramp takes its own share: 0.40 A in all, on a load current of 2.5 A. A current limit set through $$v_c$$ therefore limits the peak, not the average.

Average current-mode control puts an error amplifier with an integrator between the sensed current and a pulse-width modulator. The average now follows the command, and no comparator acts on the instantaneous current, so the instability of Figure 2 is avoided. The price is a second compensator, whose gain the current ripple limits.

## Worked example

The running converter with a compensating ramp of 40 A/ms, assumed and describing no product.

1. The current rises and falls with 80 A/ms. Without a ramp the factor is −1.00: the boundary.
2. Fed from 19 V, the duty cycle is 0.63 and the factor without a ramp is −1.71: the error grows.
3. With the ramp the factor is −0.33 for the running design and −0.46 at 19 V.
4. Plant: low-frequency gain 26.9 dB, one pole at 354 Hz.
5. Type 2 at the crossover of the voltage-mode loop: phase margin 80.7° in the model, 71.5° with the measured point.
6. Load step: the largest deviation is −62.2 mV, against −60.5 mV for the voltage-mode loop.
7. The commanded current lies 0.40 A above the average.

A cycle-by-cycle simulation of ideal elements and a model, not a measurement. Limits and wind-up belong to [Cascaded loops, limits and anti-windup](cascaded-loops-limits-and-anti-windup.md).

## Try it

```sh
python labs/power-electronics/control_current_mode.py
python labs/power-electronics/control_current_mode.py --v-in 19 --duty 0.6316 --ramp-share 0
python labs/power-electronics/control_current_mode.py --ramp-share 1.0 --no-measurement
```

The script needs only Python and uses no AIPE tool. It compares the geometric factor with its own cycle-by-cycle simulation, the plant model with points measured on it, and the load step with the voltage-mode loop of `control_core.py`. It says which part it skipped and why.

Predict first: with a ramp equal to the falling slope, is the low-frequency gain higher or lower than in the worked example?

## Check yourself

1. A buck converter runs from 48 V to 36 V under peak current-mode control without a ramp. By what factor is an error of the inductor current multiplied each period?
2. Its inductance is 100 μH. Which slope must the compensating ramp exceed for the error to die out?
3. With a sensing gain of 0.1 V/A, what is that slope at the comparator, as a voltage?
4. A current-mode converter has a sensing gain of 0.1 V/A, a load of 10 Ω and a capacitor of 220 μF whose series resistance is neglected. Give the low-frequency gain and the pole of the plant, with an ideal current source.
5. Under peak control without a ramp the commanded current is 4 A and the ripple is 0.6 A. What is the average inductor current, and what would it be under average current-mode control?

<details><summary>Answers</summary>

1. $$D$$ = 36/48 = 0.75, so the factor is −0.75/0.25 = −3: the error triples each period.
2. $$m_1$$ = 12 V/100 μH = 120 A/ms and $$m_2$$ = 36 V/100 μH = 360 A/ms. The size of the factor is below one when $$m_2 - m_c < m_1 + m_c$$, that is $$m_c$$ > (360 − 120)/2 = 120 A/ms.
3. 0.1 V/A × 120 A/ms = 12 V/ms, or 12 mV per microsecond.
4. Gain: 10 Ω/0.1 Ω = 100, which is 40 dB. Pole: 1/(2π × 10 Ω × 220 μF) = 72.3 Hz.
5. Peak control: 4 A − 0.3 A = 3.7 A. Average current-mode control: 4 A, whatever the ripple.

</details>

## Where AIPE uses this

No AIPE tool models current-mode control today. The control-loop checklist of [AIPE Simulation Skills](https://github.com/AIPE-Labs/AIPE-Simulation-Skills/blob/v0.3.1/pe-control-loop-debug/references/control-loop-checklist.md) lists oscillation near half the switching frequency and slope compensation as things to check; it is a written procedure, not a calculation. This lesson's lab therefore stands alone, checked against its own switched simulation.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on current-programmed control.
- J. G. Kassakian, D. J. Perreault, G. C. Verghese and M. F. Schlecht, *Principles of Power Electronics*, 2nd edition, Cambridge University Press, 2023: the chapters on dynamics and control.
- MIT 6.622 — Power Electronics (Spring 2023), https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous lesson: [Voltage-mode control and compensator design](voltage-mode-control-and-compensator-design.md). Next: [Input filter design and its interaction with the control loop](input-filter-design-and-loop-interaction.md).
