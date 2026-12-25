# Feedback, loop gain and stability margins

> Module: `f.signals` · Signals and feedback, lesson 2 · Level: undergraduate · Suggested time: 60 minutes · Lab: `labs/foundations/feedback_margins.py`

A regulator measures what it has, compares it with what it wants and acts on the difference. With enough gain this makes a circuit precise; with too much gain, or with an answer that comes too late, it makes the circuit oscillate.

## What you will be able to do

- Find the loop gain of a feedback loop and say what it does to the error.
- Read crossover frequency, phase margin and gain margin on the Bode plot of a loop gain.
- Predict from the phase margin how the closed loop answers a step.

## The key picture

![Three step responses of one loop: one creeps up to the reference, one reaches it quickly with a small overshoot, one shoots far over it and rings](../../../assets/foundations/signals-and-feedback/s2-three.svg)

*Figure 1. One loop with three gains of its controller: phase margins of 76°, 62° and 17°.*

## The loop

![Placeholder for a block diagram: reference, subtraction, error, controller, delay, plant, output, and the output fed back to the subtraction](../../../assets/foundations/signals-and-feedback/s2-loop.svg)

*Figure 2. The loop of this lesson (the block diagram is still to be drawn).*

The reference $$r$$ is what is wanted, and the output $$y$$ is what is measured. Their difference, the error $$e = r - y$$, passes through the controller and the plant, the thing being controlled, and comes out as $$y$$. The product of all transfer functions once round the loop is the loop gain $$T(s)$$, and solving $$y = T\,(r - y)$$ gives

$$
\frac{y}{r} = \frac{T}{1 + T}, \qquad \frac{e}{r} = \frac{1}{1 + T}
$$

The first ratio is the closed-loop gain, which is not the loop gain. This lesson uses one loop throughout: an integrating controller, a pure delay and a plant with one pole,

$$
T(s) = \frac{\omega_i}{s}\cdot\frac{\mathrm{e}^{-sT_d}}{1 + s/\omega_p}
$$

with $$\omega_i$$ = 20 krad/s (thousands of radians per second), $$\omega_p$$ = 100 krad/s and $$T_d$$ = 15 μs, assumed round values that describe no product. The delay stands for the computing and modulation delay of a digitally controlled converter, which the planned lesson *Digital control: sampling, delay and discrete compensators* treats.

## Loop gain shrinks the error

![A curve on logarithmic axes that falls from 50 percent of error at a loop gain of 1 to 0.1 percent at a loop gain of 1000](../../../assets/foundations/signals-and-feedback/s2-error.svg)

*Figure 3. The error that remains, against a constant loop gain.*

Where the loop gain is large, $$1/(1 + T)$$ is small and $$T/(1 + T)$$ is almost one: the output follows the reference, whatever the plant is in detail. The operational amplifier is the first example. Its own gain is huge and poorly known, say 100 000 (assumed), and a gain of 10 is wanted; two resistors feed 0.1 of the output back, the loop gain is 10 000, and the closed-loop gain is 9.999, set by the resistors.

The integrator of our loop does the same along the frequency axis. Its gain grows without limit towards low frequencies, so a constant reference is met with no error at all. At 50 Hz the loop gain is still 64 and the error 1.6 %.

## Why a loop can oscillate

![Three sine curves in step with one another: a dashed one of amplitude 1, a small one a quarter as large, and one that lies exactly on the dashed one](../../../assets/foundations/signals-and-feedback/s2-return.svg)

*Figure 4. A sine sent round the loop at 10.5 kHz, where the loop turns its phase by 180°.*

A pole delays a sine, and a delay delays it by more degrees the higher the frequency, so the phase of $$T$$ falls steadily. Where it has reached −180° the signal comes back upside down, and the subtraction turns it over once more. What was meant to oppose now adds.

If the loop gain at that frequency is one or more, the signal that returns is as large as the one that left, and the loop keeps it going by itself. So the loop gain must have fallen below one before its phase reaches −180°.

## Reading the margins

![The loop gain and its phase over a logarithmic frequency axis, with a bar for the phase margin at the crossover frequency and a bar for the gain margin where the phase is minus 180 degrees](../../../assets/foundations/signals-and-feedback/s2-margins.svg)

*Figure 5. The Bode plot of the loop gain, with both margins.*

Both margins are read on the Bode plot of the loop gain, never on that of the closed loop. The crossover frequency is where the loop gain is one, 0 dB. The phase margin says how far the phase there still is from −180°:

$$
\varphi_m = 180^\circ + \angle T(j\omega_c)
$$

For our loop the phase at the angular frequency $$\omega$$ is, in degrees,

$$
\angle T(j\omega) = -90^\circ - \arctan\frac{\omega}{\omega_p} - \omega T_d\cdot\frac{180^\circ}{\pi}
$$

The gain margin is read at the frequency where the phase is −180°: the number of decibels by which the loop gain there lies below 0 dB. Both margins are positive in a stable loop. Mind the units: $$\omega = 2\pi f$$ is in rad/s and $$f$$ in Hz, and a decibel value is $$20\log_{10}$$ of a ratio of voltages.

## Margins and the step response

![A step response that reaches the reference quickly and passes it by a few percent, with a dot at its highest point](../../../assets/foundations/signals-and-feedback/s2-step.svg)

*Figure 6. The step response of the closed loop; on the website the gain of the controller can be changed.*

Raising $$\omega_i$$ lifts the whole gain curve and moves the crossover to the right, where the phase is lower. The loop becomes faster and its phase margin smaller, and the step response shows that as overshoot. Near 60° the output settles quickly and passes the reference by a few percent; below about 45° it rings, and at 0° it never settles.

That is why designs aim for 45° to 60° of phase margin, and for about 10 dB of gain margin.

## Worked example

The loop above: $$\omega_i$$ = 20 krad/s, $$\omega_p$$ = 100 krad/s, $$T_d$$ = 15 μs.

1. Crossover: the loop gain is one at $$\omega_c$$ = 19.6 krad/s, which is 3.12 kHz.
2. Phase there: −90° from the integrator, −11.1° from the pole and −16.9° from the delay.
3. Phase margin: 180° less these three, 62.0°.
4. The phase reaches −180° at 10.5 kHz. The loop gain there is −11.9 dB, so the gain margin is 11.9 dB.
5. Step response: the output passes the reference by 4.3 %.
6. With a delay of 30 μs the crossover stays where it is, and the phase margin falls to 45.2°.

The lab finds the crossover by a numerical search and steps the closed loop in time. A calculation on a linear model, not a measurement.

## Try it

```sh
python labs/foundations/feedback_margins.py
python labs/foundations/feedback_margins.py --delay 30e-6
python labs/foundations/feedback_margins.py --integrator-gain 60e3
```

The script needs only Python. The margins stand under `loop`, the step response under `step`, and `against_gain` holds the steps of Figure 6.

Under `checks` the script raises the gain by exactly the gain margin, and its stepped loop then oscillates without growing or dying. Predict first: with a pole at 50 krad/s instead of 100 krad/s, does the phase margin rise or fall?

## Check yourself

1. At some frequency a loop gain is 200. What share of a reference at that frequency remains as error?
2. An amplifier with a gain of 50 000 feeds 0.01 of its output back. What are the loop gain and the closed-loop gain?
3. A loop gain crosses 0 dB where its phase is −135°. What is the phase margin?
4. Where its phase is −180° a loop gain is 0.2. What is the gain margin, and by what factor may the gain rise?
5. A loop crosses over at 2 kHz. How much phase margin does an extra delay of 50 μs cost?

<details><summary>Answers</summary>

1. $$1/(1 + T)$$ = 1/201 = 0.50 %.
2. The loop gain is 50 000 × 0.01 = 500. The closed-loop gain is 50 000/501 = 99.80, a little below the 100 that the feedback asks for.
3. 180° − 135° = 45°.
4. $$20\log_{10}(1/0.2)$$ = 14.0 dB. The gain may rise by a factor of 5 before the loop oscillates.
5. A delay turns the phase by $$360^\circ \cdot f\,T_d$$ = 360° × 2 kHz × 50 μs = 36°.

</details>

## Where AIPE uses this

[The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) closes such a loop around the inductor of the inverter: its controller leaves a loop gain $$\omega_c/s$$, and the computing and modulation delay then takes phase margin away. That lesson shows that the delay, not the inductor, limits the bandwidth.

The planned lesson *Voltage-mode control and compensator design* designs a controller for a wanted crossover frequency and phase margin, on the plant of the planned lesson *Averaging and the small-signal model of the buck converter*. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- G. F. Franklin, J. D. Powell and A. Emami-Naeini, *Feedback Control of Dynamic Systems*, 8th edition, Pearson, 2019: the chapter on the frequency-response design method.
- K. J. Åström and R. M. Murray, *Feedback Systems: An Introduction for Scientists and Engineers*, 2nd edition, Princeton University Press, 2021: the chapters on frequency domain analysis and design.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on controller design.
- MIT 6.302 — Feedback Systems (Spring 2007), https://ocw.mit.edu/courses/6-302-feedback-systems-spring-2007/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Transfer functions and Bode plots](transfer-functions-and-bode-plots.md). Next written lesson of the course: [The switching cell: buck, boost and the half-bridge](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.md).
