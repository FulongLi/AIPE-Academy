# Feedback, loop gain and stability margins

> Module: `f.signals` · Signals and feedback, lesson 2 · Level: undergraduate · Suggested time: 60 minutes · Lab: `labs/foundations/feedback_margins.py`

A regulator measures what it has, compares it with what it wants and acts on the difference. With enough gain this makes a circuit precise; with too much, or too late, it makes the circuit oscillate.

## What you will be able to do

- Find the loop gain of a feedback loop and say what it does to the error.
- Read crossover frequency, phase margin and gain margin on the Bode plot of a loop gain.
- Predict from the phase margin how the closed loop answers a step.

## The key picture

![Three step responses of one loop: one creeps up to the reference, one reaches it quickly with a small overshoot, one shoots far over it and rings](../../../assets/foundations/signals-and-feedback/s2-three.svg)

*Figure 1. One loop with three gains of its controller: phase margins of 76°, 62° and 17°.*

## The loop

![Block diagram: the reference r enters a subtraction, the error e passes through the controller, the delay and the plant to the output y, and a line takes y back to the subtraction](../../../assets/foundations/signals-and-feedback/s2-loop.svg)

*Figure 2. The loop of this lesson, the case $$\beta = 1$$: the output is fed back directly.*

The reference $$r$$ is what is wanted, and the output $$y$$ is what is measured. A forward path of gain $$A$$ acts on their difference, and a fraction $$\beta$$ of the output is fed back: $$y = A\,(r - \beta y)$$. The product once round the loop, $$T = A\beta$$, is the loop gain; the minus sign of the subtraction is not counted in it.

$$
\frac{y}{r} = \frac{A}{1 + T} = \frac{1}{\beta}\cdot\frac{T}{1 + T}
$$

$$
\frac{e}{r} = \frac{1}{1 + T}
$$

The first ratio is the closed-loop gain, which is not the loop gain; $$e = r - \beta y$$ is the error. The loop of this lesson feeds its output back directly, $$\beta = 1$$, and its forward path is an integrating controller, a pure delay and a plant with one pole:

$$
T(s) = \frac{\omega_i}{s}\cdot\frac{\mathrm{e}^{-sT_d}}{1 + s/\omega_p}
$$

with $$\omega_i$$ = 20 krad/s (thousands of radians per second), $$\omega_p$$ = 100 krad/s and $$T_d$$ = 15 μs, assumed round values that describe no product. The delay stands for the computing and modulation delay of digital control, the subject of [Digital control: sampling, delay and discrete compensators](../../power-electronics/modelling-and-control/digital-control-sampling-and-delay.md).

## Loop gain shrinks the error

![A curve on logarithmic axes that falls from 50 percent of error at a loop gain of 1 to 0.1 percent at a loop gain of 1000](../../../assets/foundations/signals-and-feedback/s2-error.svg)

*Figure 3. The error that remains, against a constant loop gain.*

Where the loop gain is large, $$T/(1 + T)$$ is almost 1 and the closed-loop gain is almost $$1/\beta$$, whatever $$A$$ is in detail. The non-inverting connection of an operational amplifier is the first example. The amplifier is $$A$$, huge and poorly known, say 100 000 at low frequencies (assumed; it falls as the frequency rises), and two resistors feed $$\beta$$ = 0.1 of the output back.

The loop gain is 10 000, and the closed-loop gain is 9.999 where 10 is wanted. With half the amplifier gain it is still 9.998: the resistors set the gain, not the amplifier.

The integrator of our loop does the same along the frequency axis. Dividing by $$s$$ is integrating, with a gain $$\omega_i/\omega$$ that grows without limit towards low frequencies, so a constant reference leaves no error. At 50 Hz the loop gain is still 64 and the error about 1/64 of the reference, 1.6 %.

## Why a loop can oscillate

![Three sine curves in step with one another: a dashed one of amplitude 1, a small one a quarter as large, and one that lies exactly on the dashed one](../../../assets/foundations/signals-and-feedback/s2-return.svg)

*Figure 4. A sine sent round the loop at 10.5 kHz, where the loop turns its phase by 180°.*

The integrator turns the phase by −90° at every frequency and the pole by up to −90° more. The delay changes no amplitude, but its lag grows in proportion to the frequency. Where the phase of $$T$$ has reached −180° the signal comes back upside down, and the subtraction turns it over once more: what was meant to oppose now adds.

If the loop gain there is 1 or more, what returns is at least as large as what left, and the loop keeps it going by itself. In a loop like this one, whose gain and phase only fall, the gain must therefore be below 1 before the phase reaches −180°.

## Reading the margins

![The loop gain and its phase over a logarithmic frequency axis, with a bar for the phase margin at the crossover frequency and a bar for the gain margin where the phase is minus 180 degrees](../../../assets/foundations/signals-and-feedback/s2-margins.svg)

*Figure 5. The Bode plot of the loop gain, with both margins.*

Both margins are read on the Bode plot of the loop gain, never on that of the closed loop. The crossover frequency is where the loop gain is 1, 0 dB. The phase margin is the distance of the phase there from −180°:

$$
\varphi_m = 180^\circ + \angle T(j\omega_c)
$$

For our loop the size of the loop gain at the angular frequency $$\omega$$ is

$$
\lvert T(j\omega) \rvert = \frac{\omega_i}{\omega\,\sqrt{1 + (\omega/\omega_p)^2}}
$$

without the delay, and its phase in degrees is

$$
\angle T(j\omega) = -90^\circ - \arctan\frac{\omega}{\omega_p}
$$

$$
{} - \omega T_d\cdot\frac{180^\circ}{\pi}
$$

The gain margin is read where the phase is −180°: the decibels by which the loop gain there lies below 0 dB. In a loop like this one both margins are positive when it is stable. Mind the units: $$\omega = 2\pi f$$ in rad/s, $$f$$ in Hz, decibels as $$20\log_{10}$$ of a voltage ratio.

## Margins and the step response

![A step response that reaches the reference quickly and passes it by a few percent, with a dot at its highest point](../../../assets/foundations/signals-and-feedback/s2-step.svg)

*Figure 6. The step response of the closed loop; on the AIPE website the gain of the controller can be changed.*

Raising $$\omega_i$$ lifts the whole loop-gain curve and moves the crossover to the right, where the phase is lower: the loop becomes faster, its phase margin smaller, and the step response overshoots. Near 60° the output passes the reference by a few percent; below about 45° it rings, and at 0° it never settles. Hence the usual aim: 45° to 60° of phase margin and about 10 dB of gain margin.

## Worked example

The loop above: $$\omega_i$$ = 20 krad/s, $$\omega_p$$ = 100 krad/s, $$T_d$$ = 15 μs.

1. Crossover: $$\lvert T \rvert$$ is 1 at $$\omega_c$$ = 19.6 krad/s, a little below $$\omega_i$$ because the pole lies far above. That is 3.12 kHz.
2. Phase there: −90° from the integrator, −11.1° from the pole and −16.9° from the delay.
3. Phase margin: 180° less these three, 62.0°.
4. The phase reaches −180° at 10.5 kHz. The loop gain there is −11.9 dB, so the gain margin is 11.9 dB.
5. Step response: the output passes the reference by 4.3 %.
6. With a delay of 30 μs the crossover stays where it is, because a delay changes no amplitude, and the phase margin falls to 45.2°.

The lab searches the crossover numerically and steps the closed loop in time. A calculation on a linear model, not a measurement.

## Try it

```sh
python labs/foundations/feedback_margins.py
python labs/foundations/feedback_margins.py --delay 30e-6
python labs/foundations/feedback_margins.py --integrator-gain 60e3
python labs/foundations/feedback_margins.py --pole 50e3
```

The margins stand under `loop`, the steps of Figure 6 under `against_gain`.

Predict first, then run the last command: does a pole at 50 krad/s instead of 100 krad/s raise or lower the phase margin?

## Check yourself

1. At some frequency a loop gain is 200. What share of a reference at that frequency remains as error?
2. An amplifier with a gain of 50 000 feeds 0.01 of its output back. What are the loop gain and the closed-loop gain?
3. A loop gain crosses 0 dB where its phase is −135°. What is the phase margin?
4. Where its phase is −180° a loop gain is 0.2. What is the gain margin, and by what factor may the gain rise?
5. A loop crosses over at 2 kHz. How much phase margin does an extra delay of 50 μs cost?

<details><summary>Answers</summary>

1. $$1/(1 + T)$$ = 1/201 = 0.50 %.
2. The loop gain is $$T = A\beta$$ = 50 000 × 0.01 = 500. The closed-loop gain is $$A/(1 + T)$$ = 50 000/501 = 99.80, a little below the 100 that the feedback asks for.
3. 180° − 135° = 45°.
4. $$20\log_{10}(1/0.2)$$ = 14.0 dB. The gain may rise by a factor of 5 before the loop oscillates.
5. A delay turns the phase by $$360^\circ \cdot f\,T_d$$ = 360° × 2 kHz × 50 μs = 36°.

</details>

## Where AIPE uses this

[The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md) closes such a loop around the inductor of the inverter: its controller leaves a loop gain $$\omega_c/s$$, and the delay, not the inductor, limits the bandwidth, roughly the crossover frequency.

Two lessons build on this one: [Averaging and the small-signal model of the buck converter](../../power-electronics/modelling-and-control/averaging-and-the-buck-small-signal-model.md) supplies a plant, [Voltage-mode control and compensator design](../../power-electronics/modelling-and-control/voltage-mode-control-and-compensator-design.md) its controller. No AIPE tool is needed for this lesson.

## Sources

Further reading; nothing below is reproduced here. The bibliographic details have not yet been verified online.

- G. F. Franklin, J. D. Powell and A. Emami-Naeini, *Feedback Control of Dynamic Systems*, 8th edition, Pearson, 2019: the chapter on the frequency-response design method.
- K. J. Åström and R. M. Murray, *Feedback Systems: An Introduction for Scientists and Engineers*, 2nd edition, Princeton University Press, 2021: the chapters on frequency domain analysis and design.
- R. W. Erickson and D. Maksimović, *Fundamentals of Power Electronics*, 3rd edition, Springer, 2020: the chapter on controller design.
- MIT 6.302 — Feedback Systems (Spring 2007), https://ocw.mit.edu/courses/6-302-feedback-systems-spring-2007/

This lesson has been independently developed by AIPE Academy with reference to the academic scope of the above course. MIT OpenCourseWare is an external educational resource released under its own licence (generally CC BY-NC-SA 4.0). AIPE Academy is not affiliated with or endorsed by MIT.

Previous: [Transfer functions and Bode plots](transfer-functions-and-bode-plots.md). Next: [The switching cell: buck, boost and the half-bridge](../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.md).
